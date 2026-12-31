"""Nova de 12 articulaciones para el proyecto multiagente (fase 1, 23-dic-2026).

Envuelve el modelo `nova12.xml` con lo que necesitan el entorno y la política:
  · control de impedancia variable: cada articulación es un resorte con amortiguador cuyo objetivo (ángulo), rigidez
    (kp) y amortiguamiento (kv) se fijan en cada paso de control. MuJoCo lo aplica con un actuador de posición:
    τ = kp·(objetivo − q) − kv·q̇;
  · lecturas de sensores: ángulos y velocidades, IMU (gravedad en el cuerpo, giro y velocidad), contacto de cada pie
    y 12 rayos de profundidad del terreno de enfrente;
  · observación por pata (para el agente de esa pata) con identificador de pata.
"""
from __future__ import annotations

from pathlib import Path

import mujoco
import numpy as np

MODELO = Path(__file__).resolve().with_name("nova12.xml")
PATAS = ("FL", "FR", "RL", "RR")
NOMBRE_PATA = {"FL": "front_left", "FR": "front_right", "RL": "rear_left", "RR": "rear_right"}
ARTICULACIONES = [f"{NOMBRE_PATA[p]}_{a}_joint" for p in PATAS for a in ("coxa", "femur", "tibia")]
KP_NOMINAL, KV_NOMINAL = 40.0, 4.0          # los del modelo original
KP_RANGO = (10.0, 80.0)                     # rigidez permitida (N·m/rad), la política elige dentro de este rango
RAYO_MAX = 0.6                              # distancia máxima de un rayo (m); sin choque = RAYO_MAX


class Nova12:
    def __init__(self, dt_control: float = 0.02, terreno: bool = False):
        if terreno:   # choca el mapa de alturas y no el plano; se decide al compilar (la tabla de colisiones se arma ahí)
            xml = MODELO.read_text()
            xml = xml.replace('material="piso"/>', 'material="piso" contype="0" conaffinity="0" rgba="0 0 0 0"/>', 1)
            xml = xml.replace('rgba="0.55 0.6 0.5 0" contype="0" conaffinity="0" group="1"/>', 'rgba="0.55 0.6 0.5 1" group="1"/>', 1)
            self.m = mujoco.MjModel.from_xml_string(xml)
        else:
            self.m = mujoco.MjModel.from_xml_path(str(MODELO))
        self.d = mujoco.MjData(self.m)
        self.sub = max(1, round(dt_control / self.m.opt.timestep))
        self.dt = self.sub * self.m.opt.timestep
        self.act = [mujoco.mj_name2id(self.m, mujoco.mjtObj.mjOBJ_ACTUATOR, j.replace("_joint", "_act"))
                    for j in ARTICULACIONES]
        self.qadr = [self.m.jnt_qposadr[mujoco.mj_name2id(self.m, mujoco.mjtObj.mjOBJ_JOINT, j)] for j in ARTICULACIONES]
        self.vadr = [self.m.jnt_dofadr[mujoco.mj_name2id(self.m, mujoco.mjtObj.mjOBJ_JOINT, j)] for j in ARTICULACIONES]
        self.base = mujoco.mj_name2id(self.m, mujoco.mjtObj.mjOBJ_BODY, "base_link")
        self.lo = self.m.actuator_ctrlrange[self.act, 0].copy()
        self.hi = self.m.actuator_ctrlrange[self.act, 1].copy()
        self.sens = {n: (self.m.sensor_adr[i], self.m.sensor_dim[i])
                     for i in range(self.m.nsensor) for n in [mujoco.mj_id2name(self.m, mujoco.mjtObj.mjOBJ_SENSOR, i)]}
        self.pie = [f"{NOMBRE_PATA[p]}_contact" for p in PATAS]
        self.rayos = sorted(n for n in self.sens if n.startswith("d_rayo_"))
        key = mujoco.mj_name2id(self.m, mujoco.mjtObj.mjOBJ_KEY, "stand")
        self.postura_pie = self.m.key_ctrl[key].copy()
        self.reset()

    # ── control ────────────────────────────────────────────────────────────────────────────────────────────────
    def reset(self, ruido: float = 0.0, rng: np.random.Generator | None = None):
        mujoco.mj_resetDataKeyframe(self.m, self.d, mujoco.mj_name2id(self.m, mujoco.mjtObj.mjOBJ_KEY, "stand"))
        if ruido and rng is not None:
            self.d.qpos[self.qadr] += rng.normal(0, ruido, 12)
        self.fijar_impedancia(np.full(12, KP_NOMINAL))
        mujoco.mj_forward(self.m, self.d)

    def fijar_impedancia(self, kp: np.ndarray, amortiguamiento_relativo: float = 0.1):
        """Rigidez kp por articulación (N·m/rad); el amortiguamiento sigue a la rigidez: kv = ζ·kp (ζ = 0,1 como el
        modelo original, 40 → 4)."""
        kp = np.clip(np.asarray(kp, float), *KP_RANGO)
        kv = amortiguamiento_relativo * kp
        for a, k, v in zip(self.act, kp, kv):
            self.m.actuator_gainprm[a, 0] = k
            self.m.actuator_biasprm[a, 1] = -k
            self.m.actuator_biasprm[a, 2] = -v
        self.kp = kp

    def paso(self, objetivo: np.ndarray, kp: np.ndarray | None = None):
        """Un paso de control: ángulos objetivo (12) y, opcionalmente, rigidez (12 o 4 por pata)."""
        if kp is not None:
            kp = np.asarray(kp, float)
            self.fijar_impedancia(np.repeat(kp, 3) if kp.size == 4 else kp)
        self.d.ctrl[self.act] = np.clip(objetivo, self.lo, self.hi)
        for _ in range(self.sub):
            mujoco.mj_step(self.m, self.d)

    def empujar(self, fuerza_xyz: np.ndarray):
        """Perturbación: fuerza externa sobre el cuerpo (N) durante el próximo paso."""
        self.d.xfrc_applied[self.base, :3] = fuerza_xyz

    # ── sensores ───────────────────────────────────────────────────────────────────────────────────────────────
    def _s(self, nombre):
        a, n = self.sens[nombre]
        return self.d.sensordata[a:a + n]

    def lecturas(self) -> dict:
        quat = self._s("imu_orientation")
        rot = np.zeros(9); mujoco.mju_quat2Mat(rot, quat)
        gravedad_cuerpo = rot.reshape(3, 3).T @ np.array([0, 0, -1.0])     # hacia dónde cae la gravedad, visto por el robot
        rayos = np.array([self._s(r)[0] for r in self.rayos])
        rayos = np.where((rayos < 0) | (rayos > RAYO_MAX), RAYO_MAX, rayos)
        return dict(q=self.d.qpos[self.qadr].copy(), dq=self.d.qvel[self.vadr].copy(),
                    gravedad=gravedad_cuerpo, giro=self._s("imu_gyro").copy(),
                    vel=rot.reshape(3, 3).T @ self._s("imu_linvel"),
                    contacto=np.array([self._s(p)[0] > 0.0 for p in self.pie], float),
                    rayos=rayos, altura=float(self.d.xpos[self.base][2]),
                    pos=self.d.xpos[self.base].copy())

    def observacion_pata(self, i: int, lect: dict, comando: list, accion_previa: np.ndarray) -> np.ndarray:
        """Lo que ve el agente de la pata i: sus 3 ángulos y velocidades, contacto, IMU, comando, su acción previa,
        su identificador (one-hot) y el contacto y ángulos de sus 2 vecinas (la del mismo lado y la del frente)."""
        vecinas = {0: (1, 2), 1: (0, 3), 2: (3, 0), 3: (2, 1)}[i]
        s = slice(3 * i, 3 * i + 3)
        partes = [lect["q"][s] - self.postura_pie[s], 0.1 * lect["dq"][s], [lect["contacto"][i]],
                  lect["gravedad"], 0.25 * lect["giro"], comando, accion_previa[4 * i:4 * i + 4], np.eye(4)[i]]
        for v in vecinas:
            partes += [lect["q"][3 * v:3 * v + 3] - self.postura_pie[3 * v:3 * v + 3], [lect["contacto"][v]]]
        return np.concatenate([np.asarray(p, float).ravel() for p in partes]).astype(np.float32)
