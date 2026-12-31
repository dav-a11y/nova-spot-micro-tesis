"""Entorno de locomoción multiagente del Nova (fase 1 → 2): un agente por pata, para entrenar con MAPPO.

Cada paso de control (50 Hz):
  · cada pata i recibe su observación (Nova12.observacion_pata + comando + su reloj de fase sin/cos) y devuelve
    4 acciones en [−1, 1]: 3 para sus articulaciones (coxa, fémur y tibia, **ninguna fija**) y 1 para su rigidez;
  · el crítico central recibe la observación global: las 4 observaciones + velocidad real del cuerpo + altura +
    rayos del terreno + rigideces (información privilegiada que la política no tiene);
  · la recompensa es **común** a las 4 patas y sigue docs/05_recompensa.md: premios positivos acotados, castigos
    pequeños, suma nunca negativa; las reglas prohibidas (caída, cuerpo en el suelo, articulación pegada al tope)
    terminan el episodio (CaT) en vez de castigarse.

Modos de acción (se elige con una corrida corta, ver BITACORA):
  · "residuo": ángulo = marcha nominal fluida + 0,5 rad·a  (la marcha nominal da el ritmo; la red corrige todo);
  · "absoluto": ángulo = postura de pie + rango·a          (la red decide todo desde cero).
Los comandos y la marcha cambian al azar dentro del episodio, y hay empujones al azar.

Terreno irregular (31-dic-2026, `terreno_max` > 0): en cada episodio se genera un relieve nuevo en el mapa de alturas
del modelo (lomas suaves + baches + rugosidad), con desnivel máximo `terreno_max` (m); el inicio es plano. Con
`terreno_modo="uniforme"` el desnivel de cada episodio se sortea entre 0 y `terreno_max` (entrenamiento); con
"fijo" es siempre `terreno_max` (evaluación). La altura del cuerpo y la de los pies se miden respecto al suelo de
debajo. La política sigue ciega: solo el crítico ve el terreno (rayos).
"""
from __future__ import annotations

import math
import sys
from dataclasses import dataclass
from pathlib import Path

import mujoco
import numpy as np

CODIGO = Path(__file__).resolve().parents[1]
for sub in ("comandos", "robots", "marchas"):
    if str(CODIGO / sub) not in sys.path:
        sys.path.insert(0, str(CODIGO / sub))
from interfaz_comando import MARCHAS, Comando, GestorComandos  # noqa: E402
from marchas_nominales import MarchaNominal  # noqa: E402
from nova12 import KP_RANGO, Nova12  # noqa: E402


@dataclass
class Configuracion:
    modo_accion: str = "residuo"          # "residuo" o "absoluto"
    residuo_max: float = 0.5              # rad, en modo residuo (cubre todo el rango útil de cada articulación)
    duracion_s: float = 20.0
    cambio_comando_s: tuple = (2.0, 5.0)  # cada cuánto cambia el comando al azar
    prob_quieto: float = 0.1
    girar_en_sitio: bool = False          # como un carro: solo se gira avanzando o retrocediendo
    prob_empujon: float = 0.004           # por paso (≈ un empujón cada 5 s)
    fuerza_empujon: tuple = (4.0, 12.0)   # N, durante 0,1 s
    terreno_max: float = 0.0              # desnivel máximo del terreno irregular (m); 0 = piso plano
    terreno_modo: str = "uniforme"        # "uniforme": desnivel al azar en [0, max] por episodio; "fijo": siempre max
    # pesos de premios y castigos (docs/05_recompensa.md)
    w_vel: float = 1.0
    w_giro: float = 0.5
    w_marcha: float = 0.5
    w_paso: float = 0.2
    w_nivel: float = 0.3
    w_altura: float = 0.2
    c_energia: float = 0.0005
    c_suavidad: float = 0.01
    c_rigidez: float = 0.05


class LocomocionMultiagente:
    N_PATAS = 4
    N_ACCION = 4

    def __init__(self, cfg: Configuracion | None = None, semilla: int = 0):
        self.cfg = cfg or Configuracion()
        self.rng = np.random.default_rng(semilla)
        self.robot = Nova12(dt_control=0.02, terreno=self.cfg.terreno_max > 0)
        self.dt = self.robot.dt
        self.max_pasos = int(self.cfg.duracion_s / self.dt)
        m = self.robot.m
        self.geom_cuerpo = [g for g in range(m.ngeom) if m.geom_bodyid[g] == self.robot.base]
        g_plano = mujoco.mj_name2id(m, mujoco.mjtObj.mjOBJ_GEOM, "floor")
        g_terreno = mujoco.mj_name2id(m, mujoco.mjtObj.mjOBJ_GEOM, "terreno")
        self.hf = mujoco.mj_name2id(m, mujoco.mjtObj.mjOBJ_HFIELD, "terreno")
        self.hf_n = int(m.hfield_nrow[self.hf]); self.hf_r = float(m.hfield_size[self.hf][0])
        self.hf_z = float(m.hfield_size[self.hf][2])
        self.alturas = np.zeros((self.hf_n, self.hf_n))
        self.geom_piso = (g_plano, g_terreno)
        self.sitio_pie = [mujoco.mj_name2id(m, mujoco.mjtObj.mjOBJ_SITE, f"{p}_foot_site")
                          for p in ("front_left", "front_right", "rear_left", "rear_right")]
        jnt = [mujoco.mj_name2id(m, mujoco.mjtObj.mjOBJ_JOINT, j) for j in __import__("nova12").ARTICULACIONES]
        self.lim = m.jnt_range[jnt].copy()
        self.reset()

    # ── comandos al azar ───────────────────────────────────────────────────────────────────────────────────────
    def _nuevo_comando(self):
        marcha = self.rng.choice(list(MARCHAS))
        mm = MARCHAS[marcha]
        if self.rng.random() < self.cfg.prob_quieto:
            self.objetivo = Comando(marcha=marcha)
        else:
            vx = float(self.rng.uniform(*mm.vx_rango))
            v_max = max(abs(mm.vx_rango[0]), abs(mm.vx_rango[1]))
            volante = float(self.rng.uniform(-1, 1)) * (self.rng.random() < 0.6)
            giro = mm.giro_max * volante * (1.0 if self.cfg.girar_en_sitio else vx / v_max)
            self.objetivo = Comando(vx=vx, vy=float(self.rng.uniform(-0.05, 0.05)), giro=giro,
                                    altura=float(self.rng.uniform(0.17, 0.22)), marcha=marcha)
        self.proximo_cambio = self.paso_k + int(self.rng.uniform(*self.cfg.cambio_comando_s) / self.dt)

    # ── terreno irregular ──────────────────────────────────────────────────────────────────────────────────────
    def _ruido(self, celdas: int) -> np.ndarray:
        """Ruido suave: valores al azar en una malla gruesa de celdas×celdas, interpolados (coseno) a la fina."""
        g = self.rng.uniform(-1, 1, (celdas + 1, celdas + 1))
        x = np.linspace(0, celdas, self.hf_n)
        i = np.minimum(x.astype(int), celdas - 1); t = (1 - np.cos(np.pi * (x - i))) / 2
        filas = g[i] * (1 - t)[:, None] + g[i + 1] * t[:, None]
        return filas[:, i] * (1 - t)[None, :] + filas[:, i + 1] * t[None, :]

    def _generar_terreno(self):
        cfg = self.cfg
        desnivel = cfg.terreno_max if cfg.terreno_modo == "fijo" else float(self.rng.uniform(0, cfg.terreno_max))
        n = self.hf_n
        h = 0.5 * self._ruido(32) + 0.35 * self._ruido(80) + 0.15 * self.rng.uniform(-1, 1, (n, n))  # 0,5 m, 0,2 m, 5 cm
        h = (h - h.min()) / max(1e-9, h.max() - h.min()) * desnivel
        x = np.linspace(-self.hf_r, self.hf_r, n)
        r = np.hypot(*np.meshgrid(x, x))
        mezcla = np.clip((r - 0.3) / 0.5, 0, 1)                  # plano en los primeros 30 cm, transición hasta 80 cm
        h = h.mean() + (h - h.mean()) * mezcla
        self.alturas = h
        m = self.robot.m
        a = m.hfield_adr[self.hf]
        m.hfield_data[a:a + n * n] = (h / self.hf_z).ravel().astype(np.float32)
        return float(h.mean())

    def altura_suelo(self, x: float, y: float) -> float:
        """Altura del terreno (m) en (x, y), interpolación bilineal del mapa de alturas."""
        if self.cfg.terreno_max <= 0:
            return 0.0
        n, R = self.hf_n, self.hf_r
        c = np.clip((x + R) / (2 * R) * (n - 1), 0, n - 1.001); f = np.clip((y + R) / (2 * R) * (n - 1), 0, n - 1.001)
        i, j = int(f), int(c); tf, tc = f - i, c - j
        h = self.alturas
        return float((h[i, j] * (1 - tc) + h[i, j + 1] * tc) * (1 - tf) + (h[i + 1, j] * (1 - tc) + h[i + 1, j + 1] * tc) * tf)

    # ── API ────────────────────────────────────────────────────────────────────────────────────────────────────
    def reset(self, semilla: int | None = None):
        if semilla is not None:
            self.rng = np.random.default_rng(semilla)
        self.robot.reset(ruido=0.02, rng=self.rng)
        if self.cfg.terreno_max > 0:
            self.robot.d.qpos[2] += self._generar_terreno()       # el inicio plano queda a la altura media
            mujoco.mj_forward(self.robot.m, self.robot.d)
        self.gestor = GestorComandos(dt=self.dt)
        self.nominal = MarchaNominal()
        self.paso_k = 0
        self.en_tope = np.zeros(12)
        self.accion_previa = np.zeros(self.N_PATAS * self.N_ACCION)
        self.empujon = 0
        self._nuevo_comando()
        self.comando = self.gestor.actualizar(self.objetivo)
        self.q_nominal = self.nominal.paso(self.dt, self.comando, self.gestor.parametros_marcha())
        return self._observaciones()

    def _observaciones(self):
        lect = self.robot.lecturas()
        if self.cfg.terreno_max > 0:                              # altura del cuerpo sobre el suelo de debajo
            lect["altura"] -= self.altura_suelo(lect["pos"][0], lect["pos"][1])
        self.lect = lect
        vec = self.gestor.vector_politica()
        patas = np.stack([self.robot.observacion_pata(
            i, lect, vec + [math.sin(2 * math.pi * self.nominal.fases[i]), math.cos(2 * math.pi * self.nominal.fases[i])],
            self.accion_previa) for i in range(self.N_PATAS)])
        privilegiada = np.concatenate([lect["vel"], [lect["altura"]], lect["rayos"], self.robot.kp[::3] / KP_RANGO[1]])
        return {"patas": patas.astype(np.float32),
                "global": np.concatenate([patas.ravel(), privilegiada]).astype(np.float32)}

    def _angulos(self, acciones: np.ndarray) -> tuple:
        a = np.clip(acciones, -1, 1)
        art = a[:, :3].ravel()
        if self.cfg.modo_accion == "residuo":
            q = self.q_nominal + self.cfg.residuo_max * art
        else:
            centro, medio = self.lim.mean(1), 0.5 * (self.lim[:, 1] - self.lim[:, 0])
            q = self.robot.postura_pie + medio * art
            q = np.clip(q, centro - medio, centro + medio)
        kp = KP_RANGO[0] + (a[:, 3] + 1) / 2 * (KP_RANGO[1] - KP_RANGO[0])
        return q, kp

    def paso(self, acciones: np.ndarray):
        """acciones: (4, 4) en [−1, 1]. Devuelve (obs, recompensa, terminado, truncado, info)."""
        acciones = np.asarray(acciones, float).reshape(self.N_PATAS, self.N_ACCION)
        if self.paso_k >= self.proximo_cambio:
            self._nuevo_comando()
        self.comando = self.gestor.actualizar(self.objetivo)
        param = self.gestor.parametros_marcha()
        self.q_nominal = self.nominal.paso(self.dt, self.comando, param)
        q, kp = self._angulos(acciones)
        if self.empujon == 0 and self.rng.random() < self.cfg.prob_empujon:
            ang = self.rng.uniform(0, 2 * math.pi)
            self.fuerza = self.rng.uniform(*self.cfg.fuerza_empujon) * np.array([math.cos(ang), math.sin(ang), 0.0])
            self.empujon = 5
        self.robot.empujar(self.fuerza if self.empujon > 0 else np.zeros(3))
        self.empujon = max(0, self.empujon - 1)
        self.robot.paso(q, kp)
        self.paso_k += 1
        obs = self._observaciones()
        r, info = self._recompensa(acciones, param)
        terminado, motivo = self._reglas()
        truncado = self.paso_k >= self.max_pasos
        self.accion_previa = acciones.ravel().copy()
        info.update(motivo=motivo, comando=self.comando)
        return obs, r, terminado, truncado, info

    # ── recompensa (docs/05_recompensa.md) ─────────────────────────────────────────────────────────────────────
    def _recompensa(self, acciones, param):
        c, l, cfg = self.comando, self.lect, self.cfg
        vel, giro = l["vel"], l["giro"]
        premios = dict(
            vel=cfg.w_vel * math.exp(-((vel[0] - c.vx) ** 2 + (vel[1] - c.vy) ** 2) / 0.01),
            giro=cfg.w_giro * math.exp(-(giro[2] - c.giro) ** 2 / 0.1),
            nivel=cfg.w_nivel * math.exp(-(l["gravedad"][0] ** 2 + l["gravedad"][1] ** 2) / 0.02),
            altura=cfg.w_altura * math.exp(-(l["altura"] - c.altura) ** 2 / 0.0004))
        apoyo_deseado = (self.nominal.fases < param["apoyo"]).astype(float)
        premios["marcha"] = cfg.w_marcha * float(np.mean(l["contacto"] == apoyo_deseado))
        z_pie = np.array([self.robot.d.site_xpos[s][2] - self.altura_suelo(*self.robot.d.site_xpos[s][:2])
                          for s in self.sitio_pie])
        en_vuelo = apoyo_deseado == 0
        premios["paso"] = cfg.w_paso * (float(np.mean(z_pie[en_vuelo] > 0.6 * param["altura_paso_m"])) if en_vuelo.any() else 1.0)
        d = self.robot.d
        energia = float(np.sum(np.abs(d.actuator_force * d.qvel[self.robot.vadr])))
        castigos = dict(energia=cfg.c_energia * energia,
                        suavidad=cfg.c_suavidad * float(np.sum((acciones.ravel() - self.accion_previa) ** 2)),
                        rigidez=cfg.c_rigidez * float(np.mean(self.robot.kp)) / KP_RANGO[1])
        r = max(0.0, sum(premios.values()) - sum(castigos.values()))
        return r, dict(premios=premios, castigos=castigos)

    # ── reglas que terminan el episodio (CaT) ──────────────────────────────────────────────────────────────────
    def _reglas(self):
        l = self.lect
        if l["gravedad"][2] > -math.cos(math.radians(45)):
            return True, "inclinación > 45°"
        if l["altura"] < 0.10:
            return True, "cuerpo por debajo de 10 cm"
        d = self.robot.d
        for k in range(d.ncon):
            g1, g2 = d.contact[k].geom1, d.contact[k].geom2
            if (g1 in self.geom_cuerpo and g2 in self.geom_piso) or (g2 in self.geom_cuerpo and g1 in self.geom_piso):
                return True, "cuerpo tocando el suelo"
        q = l["q"]
        pegada = (q < self.lim[:, 0] + 0.02) | (q > self.lim[:, 1] - 0.02)
        self.en_tope = np.where(pegada, self.en_tope + self.dt, 0.0)
        if np.any(self.en_tope > 0.2):
            return True, "articulación pegada al tope"
        return False, ""

    @property
    def dim_obs_pata(self):
        return self._observaciones()["patas"].shape[1]

    @property
    def dim_obs_global(self):
        return self._observaciones()["global"].shape[0]
