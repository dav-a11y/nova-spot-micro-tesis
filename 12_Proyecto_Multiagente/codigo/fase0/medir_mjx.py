#!/usr/bin/env python3
"""Fase 0: ¿alcanza la RTX 3050 (6 GB) con 7,5 GB de RAM para entrenar en MuJoCo MJX?

Carga el modelo del Nova (03_ROS2/nova_sm3_description/mujoco/nova_sm3_real.xml), lo replica en N mundos en la GPU y
mide los pasos de física por segundo con acciones aleatorias. También mide 16 rayos de profundidad por robot
(mjx.ray), como los del alumno con percepción. El resultado va a docs/fase0_resultados.md.

Requisitos (entorno aparte, para no tocar .venv-mujoco):
    python3 -m venv .venv-mjx && .venv-mjx/bin/pip install -r 12_Proyecto_Multiagente/codigo/fase0/requirements-mjx.txt
Uso:
    .venv-mjx/bin/python 12_Proyecto_Multiagente/codigo/fase0/medir_mjx.py --mundos 256 1024 4096
"""
import argparse
import time
from pathlib import Path

RAIZ = Path(__file__).resolve().parents[3]
MODELO = RAIZ / "03_ROS2/nova_sm3_description/mujoco/nova_sm3_real.xml"


def medir(n_mundos, pasos=200, rayos=False):
    import jax
    import jax.numpy as jp
    import mujoco
    from mujoco import mjx

    m = mujoco.MjModel.from_xml_path(str(MODELO))
    mx = mjx.put_model(m)
    dx = mjx.put_data(m, mujoco.MjData(m))
    clave = jax.random.split(jax.random.PRNGKey(0), n_mundos)
    lote = jax.vmap(lambda k: dx.replace(ctrl=jax.random.uniform(k, (m.nu,), minval=-0.3, maxval=0.3)))(clave)
    paso = jax.jit(jax.vmap(mjx.step, in_axes=(None, 0)))
    if rayos:
        direcciones = jp.stack([jp.array([jp.cos(a), jp.sin(a), -0.3]) for a in jp.linspace(-0.6, 0.6, 16)])

        def leer(d):
            origen = d.xpos[1]
            return jax.vmap(lambda v: mjx.ray(mx, d, origen, v / jp.linalg.norm(v))[0])(direcciones)
        leer_lote = jax.jit(jax.vmap(leer))
    lote = paso(mx, lote); jax.block_until_ready(lote.qpos)          # compilación
    t = time.time()
    for _ in range(pasos):
        lote = paso(mx, lote)
        if rayos:
            dist = leer_lote(lote)
    jax.block_until_ready(lote.qpos)
    dt = time.time() - t
    return n_mundos * pasos / dt


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--mundos", type=int, nargs="+", default=[256, 1024, 4096])
    ap.add_argument("--pasos", type=int, default=200)
    a = ap.parse_args()
    import jax
    print("dispositivo:", jax.devices())
    filas = []
    for n in a.mundos:
        for rayos in (False, True):
            try:
                v = medir(n, a.pasos, rayos)
                filas.append((n, rayos, f"{v:,.0f}"))
            except Exception as e:                                  # memoria insuficiente, etc.
                filas.append((n, rayos, f"falló: {type(e).__name__}"))
            print(filas[-1], flush=True)
    salida = Path(__file__).resolve().parents[2] / "docs" / "fase0_resultados.md"
    with salida.open("w") as f:
        f.write("# Fase 0: rendimiento de MJX en este PC\n\n| Mundos | Rayos de profundidad | Pasos de física/s |\n|---|---|---|\n")
        for n, r, v in filas:
            f.write(f"| {n} | {'sí (16)' if r else 'no'} | {v} |\n")
    print("→", salida)


if __name__ == "__main__":
    main()
