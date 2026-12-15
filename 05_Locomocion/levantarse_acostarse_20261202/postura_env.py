#!/usr/bin/env python3
"""Entorno MuJoCo para levantarse y acostarse con PPO residual (2-dic-2026).

Dos tareas, una política para cada una:
  levantarse  parte acostado (cuerpo a ~3 cm del piso, patas plegadas) y debe quedar de pie (0,235 m);
  acostarse   parte de pie y debe bajar hasta acostado sin golpear el cuerpo ni ladearse.

Trayectoria base: cada pie sube o baja en línea recta bajo su cadera (cinemática inversa de fémur y tibia) con
un perfil suave de 2,5 s y luego 1,5 s quieto. La PPO suma una corrección (residual) a las 12 articulaciones:
hasta ±0,30 rad en fémures y tibias y ±0,10 rad en coxas. La tibia 1 se entrena como las demás (en el robot
físico se hará que repita lo de la tibia 2).

Para que la corrección haga falta se aleatoriza en cada episodio el torque de los servos (0,90-1,20 N·m; con
la fuente baja del 30-nov los servos no llegaban), la masa del cuerpo, la fricción del piso, el retardo de los
servos (1-3 pasos de 20 ms) y el ruido de los sensores (1°). Con 0,9 N·m la trayectoria base sola no levanta
el robot (se queda a 0,16 m).

Observación (lo que el robot podría medir, sin IMU): 12 ángulos con ruido menos la trayectoria base, avance de
la trayectoria (0-1), y la corrección previa. La recompensa usa el estado del cuerpo simulado.
"""
from __future__ import annotations

from collections import deque
from pathlib import Path

import gymnasium as gym
import mujoco
import numpy as np
from gymnasium import spaces

HERE = Path(__file__).resolve().parent
MODELO = HERE / "nova_sm3_postura.xml"
JOINTS = tuple(f"{p}_{a}_joint" for p in ("front_left", "front_right", "rear_left", "rear_right")
               for a in ("coxa", "femur", "tibia"))
L1, L2 = 0.108, 0.147          # fémur y tibia hasta el centro del pie (m)
COXA = 0.10
DE_PIE = (0.42, -0.84)         # fémur, tibia (rad) de la postura de pie de todas las marchas
ACOSTADO = (1.60, -2.70)       # fémur atrás y tibia plegada: el cuerpo queda a ~3 cm del piso
ALTURA_PIE, ALTURA_ACOSTADO = 0.235, 0.071
CONTROL_DT = 0.02
T_MOV, T_QUIETO = 2.5, 1.5
ESCALA = np.tile([0.10, 0.30, 0.30], 4)     # residual máximo (rad) de coxa, fémur, tibia
CAMBIO_MAX = 0.05                           # cambio máximo del residual por paso (rad)
TERMINOS = ("altura", "meta", "actitud", "deslizamiento", "golpe", "esfuerzo", "correccion", "suavidad", "caida")


def _fk(th, ph):
    return -L1 * np.sin(th) - L2 * np.sin(th + ph), -L1 * np.cos(th) - L2 * np.cos(th + ph)


def _ik(x, z):
    c = np.clip((x * x + z * z - L1 * L1 - L2 * L2) / (2 * L1 * L2), -1.0, 1.0)
    ph = -np.arccos(c)
    th = np.arctan2(-x, -z) - np.arctan2(L2 * np.sin(ph), L1 + L2 * np.cos(ph))
    return th, ph


_P0, _P1 = np.array(_fk(*ACOSTADO)), np.array(_fk(*DE_PIE))


def postura(s):
    """s = 0 acostado, s = 1 de pie: 12 ángulos con el pie bajo la cadera."""
    x, z = _P0 + s * (_P1 - _P0)
    th, ph = _ik(x, z)
    return np.tile([COXA, th, ph], 4)


def _roll_pitch(q):
    w, x, y, z = q
    roll = np.arctan2(2 * (w * x + y * z), 1 - 2 * (x * x + y * y))
    pitch = np.arcsin(np.clip(2 * (w * y - z * x), -1, 1))
    return roll, pitch


class PosturaEnv(gym.Env):
    metadata = {"render_modes": []}

    def __init__(self, modo="levantarse", seed=0, aleatorizar=True, ruido_deg=1.0, torque=None):
        super().__init__()
        assert modo in ("levantarse", "acostarse")
        self.modo, self.aleatorizar, self.torque_fijo = modo, aleatorizar, torque
        self.model = mujoco.MjModel.from_xml_path(str(MODELO))
        self.data = mujoco.MjData(self.model)
        self.sub = round(CONTROL_DT / self.model.opt.timestep)
        self.base = mujoco.mj_name2id(self.model, mujoco.mjtObj.mjOBJ_BODY, "base_link")
        self.qid = np.array([self.model.jnt_qposadr[mujoco.mj_name2id(self.model, mujoco.mjtObj.mjOBJ_JOINT, j)]
                             for j in JOINTS])
        self.piso = mujoco.mj_name2id(self.model, mujoco.mjtObj.mjOBJ_GEOM, "floor")
        self.masa0 = self.model.body_mass[self.base]
        self.fric0 = self.model.geom_friction[self.piso].copy()
        self.rng = np.random.default_rng(seed)
        self.ruido = np.deg2rad(ruido_deg)
        self.pasos_mov, self.max_pasos = round(T_MOV / CONTROL_DT), round((T_MOV + T_QUIETO) / CONTROL_DT)
        self.h_meta = ALTURA_PIE if modo == "levantarse" else ALTURA_ACOSTADO
        self.action_space = spaces.Box(-1.0, 1.0, (12,), np.float32)
        self.observation_space = spaces.Box(-np.inf, np.inf, (12 + 1 + 12,), np.float32)

    # --- trayectoria base -------------------------------------------------------------------------------
    def _avance(self, k):
        u = min(1.0, k / self.pasos_mov)
        return u * u * (3 - 2 * u)

    def _s(self, k):
        u = self._avance(k)
        return u if self.modo == "levantarse" else 1.0 - u

    def _h_nominal(self, k):
        return ALTURA_ACOSTADO + self._s(k) * (ALTURA_PIE - ALTURA_ACOSTADO)

    # --- gym -----------------------------------------------------------------------------------------------
    def reset(self, *, seed=None, options=None):
        if seed is not None:
            self.rng = np.random.default_rng(seed)
        m, d = self.model, self.data
        if self.aleatorizar:
            tau = self.rng.uniform(0.90, 1.20)
            m.body_mass[self.base] = self.masa0 * self.rng.uniform(0.9, 1.15)
            m.geom_friction[self.piso, 0] = self.rng.uniform(0.6, 1.1)
            self.retardo = int(self.rng.integers(1, 4))
            self.sesgo = np.deg2rad(self.rng.uniform(-1.0, 1.0, 12))
        else:
            tau, self.retardo, self.sesgo = 1.0, 2, np.zeros(12)
            m.body_mass[self.base], m.geom_friction[self.piso] = self.masa0, self.fric0
        if self.torque_fijo is not None:
            tau = self.torque_fijo
        self.tau = float(tau)
        m.actuator_forcerange[:] = [-self.tau, self.tau]
        mujoco.mj_resetData(m, d)
        q0 = postura(self._s(0))
        d.qpos[2] = (ALTURA_ACOSTADO if self.modo == "levantarse" else ALTURA_PIE) + 0.004
        d.qpos[3] = 1.0
        if self.aleatorizar:   # pequeño giro inicial
            yaw = self.rng.uniform(-np.pi, np.pi)
            d.qpos[3:7] = [np.cos(yaw / 2), 0, 0, np.sin(yaw / 2)]
        d.qpos[self.qid] = q0
        d.ctrl[:] = q0
        for _ in range(250):   # 0,5 s para asentarse
            mujoco.mj_step(m, d)
        self.k = 0
        self.res = np.zeros(12)
        self.cola = deque([q0.copy()] * self.retardo)
        self.xy0 = d.xpos[self.base, :2].copy()
        self.h_prev = float(d.xpos[self.base, 2])
        self.peor_inclinacion, self.peor_golpe = 0.0, 0.0
        self.acum = dict.fromkeys(TERMINOS, 0.0)
        return self._obs(), {}

    def _obs(self):
        q = self.data.qpos[self.qid] + self.rng.normal(0, self.ruido, 12) + self.sesgo
        return np.r_[q - postura(self._s(self.k)), self._avance(self.k), self.res / ESCALA].astype(np.float32)

    def step(self, action):
        m, d = self.model, self.data
        objetivo = np.clip(action, -1, 1) * ESCALA
        delta = np.clip(objetivo - self.res, -CAMBIO_MAX, CAMBIO_MAX)
        self.res = self.res + delta
        orden = np.clip(postura(self._s(self.k + 1)) + self.res,
                        m.actuator_ctrlrange[:, 0], m.actuator_ctrlrange[:, 1])
        self.cola.append(orden)
        d.ctrl[:] = self.cola.popleft()
        for _ in range(self.sub):
            mujoco.mj_step(m, d)
        self.k += 1

        roll, pitch = _roll_pitch(d.xquat[self.base])
        h = float(d.xpos[self.base, 2])
        vz = (h - self.h_prev) / CONTROL_DT
        self.h_prev = h
        incl = roll * roll + pitch * pitch
        self.peor_inclinacion = max(self.peor_inclinacion, np.sqrt(incl))
        desl = float(np.sum((d.xpos[self.base, :2] - self.xy0) ** 2))
        esf = float(np.mean((d.actuator_force / self.tau) ** 2))
        t = {
            # 2-dic (v2): premio positivo por seguir la altura (antes castigo cuadrático): con recompensa negativa en
            # cada paso la política aprendía a volcarse para terminar antes el episodio.
            "altura": 1.0 * np.exp(-((h - self._h_nominal(self.k)) / 0.03) ** 2),
            "meta": 1.0 * np.exp(-((h - self.h_meta) / 0.02) ** 2) * (self.k >= self.pasos_mov),
            "actitud": -5.0 * incl,
            "deslizamiento": -50.0 * desl,
            "golpe": 0.0,
            "esfuerzo": -0.2 * esf,
            "correccion": -0.02 * float(np.sum((self.res / ESCALA) ** 2)),
            "suavidad": -0.02 * float(np.sum((delta / CAMBIO_MAX) ** 2)),
            "caida": 0.0,
        }
        if h < 0.06 and vz < -0.1:          # el cuerpo baja rápido cerca del piso: golpe
            self.peor_golpe = max(self.peor_golpe, -vz)
            t["golpe"] = -10.0 * vz * vz
        volcado = abs(roll) > 0.7 or abs(pitch) > 0.7 or not np.isfinite(d.qpos).all()
        if volcado:
            # Volcarse cuesta más que cualquier final posible del episodio (3 por cada paso que faltaba).
            t["caida"] = -50.0 - 3.0 * (self.max_pasos - self.k)
        r = float(sum(t.values()))
        for kk, v in t.items():
            self.acum[kk] += v
        terminado = bool(volcado)
        truncado = self.k >= self.max_pasos
        info = {"altura": h, "roll": roll, "pitch": pitch, "torque": self.tau}
        if terminado or truncado:
            info["terminos"] = dict(self.acum)
            info["exito"] = float(self.exito(h))
        return self._obs(), r, terminado, truncado, info

    def exito(self, h):
        desl = float(np.linalg.norm(self.data.xpos[self.base, :2] - self.xy0))
        if self.peor_inclinacion > 0.20 or desl > 0.04 or self.k < self.max_pasos:
            return False
        if self.modo == "levantarse":
            return h > ALTURA_PIE - 0.02
        return h < ALTURA_ACOSTADO + 0.02 and self.peor_golpe < 0.25
