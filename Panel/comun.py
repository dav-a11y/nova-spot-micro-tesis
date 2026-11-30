"""Datos comunes del panel: rutas, marchas elegidas, parámetros de cada marcha y la orden para el robot."""
from __future__ import annotations

import json
import sys
from pathlib import Path

import numpy as np

HERE = Path(__file__).resolve().parent
RAIZ = HERE.parent
EXP = RAIZ / "Experimentos/entrenamiento_real_20261016"
sys.path.insert(0, str(EXP))
import ejecutar_politica_robot as R  # noqa: E402
E = R.E

# ══ SECCIÓN panel-marchas · Las seis marchas y su política PPO elegida ══
# Políticas elegidas (politicas_elegidas_20261105/README.md y politica_pace_20261106/README.md).
# viabilidad: % de episodios simulados viables; parecido: parecido robot–simulación (%), None si no se midió.
MARCHAS = [
    {"id": "gateo", "nombre": "Gateo", "politica": "ppo_v27_gateo_semilla_7013_4100k", "viabilidad": 100,
     "parecido": 90, "descripcion": "Una pata a la vez, con pausas: delantera izquierda, trasera derecha, "
                                    "delantera derecha, trasera izquierda."},
    {"id": "paso", "nombre": "Paso", "politica": "ppo_v24_paso_semilla_4109_200k", "viabilidad": 100,
     "parecido": 85, "descripcion": "Una pata a la vez, en el mismo orden que el gateo, pero sin pausas."},
    {"id": "trote", "nombre": "Trote", "politica": "ppo_v32_trote_semilla_9209_650k", "viabilidad": 60,
     "parecido": 80, "descripcion": "Las patas diagonales se mueven juntas: dos en el aire y dos apoyadas."},
    {"id": "carrera", "nombre": "Carrera", "politica": "ppo_v32_carrera_semilla_9301_500k", "viabilidad": 95,
     "parecido": 83, "descripcion": "Trote rápido con un instante en que las cuatro patas van en el aire."},
    {"id": "galope", "nombre": "Galope", "politica": "ppo_v32_galope_semilla_9407_475k", "viabilidad": 60,
     "parecido": 82, "descripcion": "Primero las traseras y luego las delanteras, casi juntas; las coxas abren "
                                     "al levantar la pata."},
    {"id": "pace", "nombre": "Pace", "politica": "ppo_v34_pace_semilla_9517_1600k", "viabilidad": 100,
     "parecido": None, "descripcion": "Las dos patas de un mismo lado a la vez; las coxas llevan el cuerpo "
                                      "hacia el lado apoyado."},
]
# Orden de las patas en el panel (vista desde arriba): delanteras arriba.
PATAS = [("FL", "front_left"), ("FR", "front_right"), ("RL", "rear_left"), ("RR", "rear_right")]
REGISTROS = EXP / "registros_panel"   # CSV, .config.json e .inicio.txt de cada caminata en el robot
UMBRAL_AIRE_DEG = 0.5          # tibia levantada más que esto = pata en el aire
DURACION_MAX_S = 120


# ══ SECCIÓN panel-parametros · Parámetros de la marcha y ciclo nominal ══
# Los parámetros salen del metadata.json de la política, que guarda con qué marcha se entrenó; así el
# modo nominal y el PPO caminan con la misma marcha base.
def parametros(m):
    meta = json.loads((EXP / "ppo_v10_robot" / m["politica"] / "metadata.json").read_text())
    return float(meta.get("control_dt", 0.03)), meta.get("marcha", {})


def trayectoria(m):
    """Ciclo nominal de la marcha: (dt, q en rad con forma (n, 12), tibia levantada en grados (n, 4))."""
    dt, p = parametros(m)
    E.MARCHA = p.get("tipo", m["id"])
    E.FEMUR_AMP_DEG = p.get("femur_deg", E.FEMUR_AMP_DEG)
    E.TIBIA_AMP_DEG = p.get("tibia_deg", E.TIBIA_AMP_DEG)
    E.FASE_MOV_S = p.get("fase_s", E.FASE_MOV_S)
    E.PASO_CICLO_S = p.get("ciclo_paso_s", E.PASO_CICLO_S)
    E.TROTE_CICLO_S = p.get("ciclo_trote_s", E.TROTE_CICLO_S)
    E.APERTURA_DEG = p.get("apertura_deg", E.APERTURA_DEG)
    E.COXA_AMP_DEG = p.get("coxa_deg", E.COXA_AMP_DEG)
    q = E.generar_marcha(dt)
    tibia = np.stack([-np.rad2deg(q[:, R.JOINTS.index(f"{n}_tibia_joint")] - R.STAND[2]) for _, n in PATAS], 1)
    return dt, q, tibia


def patron(tibia, muestras=48):
    """Patas en el aire a lo largo de un ciclo (para el diagrama de apoyos de cada tarjeta)."""
    idx = np.linspace(0, len(tibia), muestras, endpoint=False).astype(int)
    return [[bool(tibia[i, p] > UMBRAL_AIRE_DEG) for p in range(4)] for i in idx]


# ══ SECCIÓN panel-comando · La orden para el robot ══
# Los mismos argumentos que se escribirían a mano en la terminal. Nunca se pasa --sin-vigilancia.
def argumentos(m, modo, duracion):
    """Argumentos de ejecutar_politica_robot.py para esta caminata (la vigilancia de movimiento queda activa)."""
    dt, p = parametros(m)
    base = ["--duracion-s", f"{duracion:g}"]
    if modo == "ppo":
        return base + ["--politica", f"ppo_v10_robot/{m['politica']}/policy.zip"]
    ciclo = {"gateo": ["--fase", p["fase_s"]], "paso": ["--ciclo-paso", p["ciclo_paso_s"]]}.get(
        p.get("tipo"), ["--ciclo-trote", p["ciclo_trote_s"]])
    return base + [str(x) if isinstance(x, str) else f"{x:g}" for x in
                   ["--marcha", p["tipo"], "--dt", dt, "--femur", p["femur_deg"], "--tibia", p["tibia_deg"],
                    *ciclo, "--apertura", p["apertura_deg"], "--coxa", p["coxa_deg"]]]


def comando(m, modo, duracion):
    """Orden de ejecutar_politica_robot.py que hace esta caminata en el robot real."""
    return "python ejecutar_politica_robot.py " + " ".join(argumentos(m, modo, duracion))
# ══ FIN DE SECCIÓN ══
