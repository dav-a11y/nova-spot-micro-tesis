"""Datos comunes del panel: rutas, marchas elegidas, parámetros de cada marcha y la orden para el robot."""
from __future__ import annotations

import json
import sys
from pathlib import Path

import numpy as np

HERE = Path(__file__).resolve().parent
RAIZ = HERE.parents[1]   # raíz del repositorio (panel_web está en 08_Interfaz_grafica/)
EXP = RAIZ / "06_Aprendizaje_PPO/entrenamiento_real_20261016"
sys.path.insert(0, str(EXP))
import ejecutar_politica_robot as R  # noqa: E402
E = R.E

# ══ SECCIÓN panel-marchas · Las seis marchas y su política PPO elegida ══
# Políticas elegidas (politicas_elegidas_20261105/README.md y politica_pace_20261106/README.md).
# 30-nov-2026: gateo y paso pasan a las v32 (9009 y 9109), las mismas que se probaron en el robot ese día.
# viabilidad: % de episodios simulados viables (None si no se midió para esa política); parecido: parecido
# robot–simulación (%) de la Tabla «Similitud del movimiento real y simulado» de la tesis (v32, 60 s), None si
# no se midió.
MARCHAS = [
    {"id": "gateo", "nombre": "Gateo", "politica": "ppo_v32_gateo_semilla_9009_4600k", "viabilidad": None,
     "parecido": 84, "descripcion": "Una pata a la vez, con pausas: delantera izquierda, trasera derecha, "
                                    "delantera derecha, trasera izquierda."},
    {"id": "paso", "nombre": "Paso", "politica": "ppo_v32_paso_semilla_9109_300k", "viabilidad": None,
     "parecido": 81, "descripcion": "Una pata a la vez, en el mismo orden que el gateo, pero sin pausas."},
    {"id": "trote", "nombre": "Trote", "politica": "ppo_v32_trote_semilla_9209_650k", "viabilidad": 60,
     "parecido": 80, "descripcion": "Las patas diagonales se mueven juntas: dos en el aire y dos apoyadas."},
    {"id": "carrera", "nombre": "Carrera", "politica": "ppo_v32_carrera_semilla_9301_500k", "viabilidad": 95,
     "parecido": 83, "descripcion": "Trote rápido con un instante en que las cuatro patas van en el aire."},
    {"id": "galope", "nombre": "Galope", "politica": "ppo_v32_galope_semilla_9407_475k", "viabilidad": 60,
     "parecido": 76, "descripcion": "Primero las traseras y luego las delanteras, casi juntas; las coxas abren "
                                     "al levantar la pata."},
    {"id": "pace", "nombre": "Pace", "politica": "ppo_v34_pace_semilla_9517_1600k", "viabilidad": 100,
     "parecido": None, "descripcion": "Las dos patas de un mismo lado a la vez; las coxas llevan el cuerpo "
                                      "hacia el lado apoyado."},
]
# Orden de las patas en el panel (vista desde arriba): delanteras arriba.
PATAS = [("FL", "front_left"), ("FR", "front_right"), ("RL", "rear_left"), ("RR", "rear_right")]
# El panel puede correr desde un worktree (.worktrees/panel): las grabaciones, los programas de diagnóstico y el
# sostén de la tibia 1 viven en el árbol principal del repositorio.
PRINCIPAL = RAIZ.parent.parent if RAIZ.parent.name == ".worktrees" else RAIZ
CAMARAS = PRINCIPAL / "07_Robot_real/camaras"
EXP_PRINCIPAL = PRINCIPAL / "06_Aprendizaje_PPO/entrenamiento_real_20261016"
# 30-nov-2026 (pedido del operador): la tibia 1 queda fija y doblada en 40° (equivale al apoyo de 166° de la
# tibia 2) y la coxa 2 fija en su base (en el galope la variante 4 del firmware le sumaba +12° y se caía).
# Las caminatas en el robot se lanzan con diagnostico/politica_t1_fija.py dentro de grabar_caminata.py.
TIBIA1_FIJA_DEG = 40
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


def argumentos_robot(m, modo, duracion):
    """Como argumentos(), pero con la política en ruta absoluta: el ejecutor corre desde diagnostico/."""
    a = argumentos(m, modo, duracion)
    if "--politica" in a:
        i = a.index("--politica") + 1
        a[i] = str(EXP_PRINCIPAL / a[i])
    return a


def nombre_grabacion(m, modo, duracion):
    """Carpeta de la grabación en 07_Robot_real/camaras/grabaciones/."""
    import time
    version = m["politica"].split("_")[1] if modo == "ppo" else "nominal"
    return f"panel_{m['id']}_{version}_{duracion:g}s_t1fija{TIBIA1_FIJA_DEG}_{time.strftime('%Y%m%d_%H%M%S')}"


def comando(m, modo, duracion):
    """Orden que hace esta caminata en el robot real, con las cámaras, la tibia 1 y la coxa 2 fijas (desde
    07_Robot_real/camaras)."""
    a = argumentos(m, modo, duracion)
    if "--politica" in a:
        a[a.index("--politica") + 1] = "$PWD/../../06_Aprendizaje_PPO/entrenamiento_real_20261016/" + a[a.index("--politica") + 1]
    return (f"T1={TIBIA1_FIJA_DEG} C2_FIJA=1 python3 grabar_caminata.py --nombre <nombre> "
            "--dispositivo /dev/v4l/by-id/usb-Quanta_HP_Wide_Vision_HD_Camera_0001-video-index0 "
            "--ejecutor $PWD/diagnostico/politica_t1_fija.py -- " + " ".join(a))
# ══ FIN DE SECCIÓN ══
