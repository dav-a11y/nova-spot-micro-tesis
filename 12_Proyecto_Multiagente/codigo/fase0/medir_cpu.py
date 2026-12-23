#!/usr/bin/env python3
"""Fase 0: ¿qué tan rápido simula este PC el Nova con lo que ya está instalado (MuJoCo en la CPU, .venv-mujoco)?

Mide, con 1, 4, 8 y 12 procesos en paralelo (uno por hilo del i5-13420H):
  · pasos de control por segundo (cada paso de control = varios pasos de física, como en el entrenamiento);
  · lo mismo leyendo además 16 rayos de profundidad por paso (mj_ray), como el alumno con percepción.
Con eso estima cuánto tardaría un entrenamiento de locomoción. Resultado en docs/fase0_resultados.md.

Uso: .venv-mujoco/bin/python 12_Proyecto_Multiagente/codigo/fase0/medir_cpu.py [--segundos 10]
"""
import argparse
import time
from multiprocessing import Pool
from pathlib import Path

import numpy as np

RAIZ = Path(__file__).resolve().parents[3]
MODELO = RAIZ / "03_ROS2/nova_sm3_description/mujoco/nova_sm3_real.xml"
DT_CONTROL = 0.02          # 50 Hz, el control de la locomoción


def trabajador(args):
    segundos, rayos, semilla = args
    import mujoco
    m = mujoco.MjModel.from_xml_path(str(MODELO))
    d = mujoco.MjData(m)
    sub = max(1, round(DT_CONTROL / m.opt.timestep))
    rng = np.random.default_rng(semilla)
    base = mujoco.mj_name2id(m, mujoco.mjtObj.mjOBJ_BODY, "base_link")
    angulos = np.linspace(-0.6, 0.6, 16)
    direcciones = np.stack([np.cos(angulos), np.sin(angulos), -0.3 * np.ones(16)], 1)
    direcciones /= np.linalg.norm(direcciones, axis=1, keepdims=True)
    geomid = np.zeros(1, np.int32)
    n = 0
    fin = time.time() + segundos
    while time.time() < fin:
        d.ctrl[:] = rng.uniform(-0.3, 0.3, m.nu)
        for _ in range(sub):
            mujoco.mj_step(m, d)
        if rayos:
            o = d.xpos[base].copy()
            for v in direcciones:
                mujoco.mj_ray(m, d, o, v, None, 1, base, geomid)
        n += 1
        if d.qpos[2] < 0.05 or not np.isfinite(d.qpos).all():
            mujoco.mj_resetData(m, d)
    return n, sub


def medir(procesos, segundos, rayos):
    with Pool(procesos) as p:
        res = p.map(trabajador, [(segundos, rayos, k) for k in range(procesos)])
    return sum(r[0] for r in res) / segundos, res[0][1]


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--segundos", type=float, default=10)
    ap.add_argument("--procesos", type=int, nargs="+", default=[1, 4, 8, 12])
    a = ap.parse_args()
    filas = []
    for p in a.procesos:
        for rayos in (False, True):
            v, sub = medir(p, a.segundos, rayos)
            filas.append((p, rayos, v))
            print(f"{p:2d} procesos, rayos={'sí' if rayos else 'no'}: {v:,.0f} pasos de control/s "
                  f"({v * sub:,.0f} pasos de física/s)", flush=True)
    mejor = max(v for p, r, v in filas if not r)
    salida = Path(__file__).resolve().parents[2] / "docs" / "fase0_resultados.md"
    with salida.open("w") as f:
        f.write("# Fase 0: rendimiento de la simulación en este PC (MuJoCo en la CPU)\n\n")
        f.write(f"Medido con `codigo/fase0/medir_cpu.py`, {a.segundos:.0f} s por prueba, modelo `nova_sm3_real.xml`, "
                f"control a {1 / DT_CONTROL:.0f} Hz ({sub} pasos de física por paso de control). Solo física y "
                "rayos; la red neuronal y PPO restan velocidad.\n\n")
        f.write("| Procesos | Rayos de profundidad (16) | Pasos de control/s |\n|---|---|---|\n")
        for p, r, v in filas:
            f.write(f"| {p} | {'sí' if r else 'no'} | {v:,.0f} |\n")
        f.write("\n## Estimación de tiempos de entrenamiento (con la mitad de la velocidad medida, por la red y PPO)\n\n")
        f.write("| Pasos de control | Horas |\n|---|---|\n")
        for pasos in (10e6, 30e6, 100e6):
            f.write(f"| {pasos / 1e6:.0f} M | {pasos / (0.5 * mejor) / 3600:.1f} |\n")
    print("→", salida)


if __name__ == "__main__":
    main()
