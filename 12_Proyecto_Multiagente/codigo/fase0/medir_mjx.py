#!/usr/bin/env python3
"""Prueba de viabilidad de MJX en la GPU (29-dic-2026): ¿cuántos pasos de control/s da el Nova en la RTX 3050?

Se corre con el entorno aparte `.venv-mjx` (JAX + MJX); `.venv-mujoco` no se toca. Mide, para varios tamaños de
lote (robots simulados a la vez en la GPU), pasos de control por segundo (1 paso de control = 10 pasos de física,
50 Hz, igual que el entorno de la CPU). Variantes del modelo:
  · "original": nova12.xml tal cual (choques entre todas las piezas, sensores incluidos los rayos);
  · "solo_pies": solo chocan los pies y el cuerpo con el piso (lo usual en MJX para ganar velocidad);
  · "terreno": como "solo_pies", pero el piso es un mapa de alturas irregular (hfield).
También prueba `mjx.ray` (12 rayos por robot), por si los sensores rangefinder no están soportados.

Uso: .venv-mjx/bin/python 12_Proyecto_Multiagente/codigo/fase0/medir_mjx.py [--lotes 256 1024 4096]
"""
from __future__ import annotations

import argparse
import time
import traceback
from pathlib import Path

import jax
import jax.numpy as jnp
import mujoco
import numpy as np
from mujoco import mjx

XML = Path(__file__).resolve().parents[1] / "robots" / "nova12.xml"
SUBPASOS = 10


def modelo(variante: str) -> mujoco.MjModel:
    spec = mujoco.MjSpec.from_file(str(XML))
    if variante in ("solo_pies", "terreno"):
        for g in spec.geoms:
            es_pie = g.name.endswith("_foot")
            es_piso = g.name == "floor"
            es_cuerpo = g.parent.name == "base_link"
            if not (es_pie or es_piso or es_cuerpo):
                g.contype, g.conaffinity = 0, 0
            elif es_pie or es_cuerpo:
                g.contype, g.conaffinity = 1, 0          # chocan con el piso, no entre sí
    if variante == "terreno":
        n = 64
        rng = np.random.default_rng(0)
        alturas = rng.uniform(0, 1, (n, n)).astype(np.float32)
        hf = spec.add_hfield(name="terreno", size=[5, 5, 0.04, 0.05], nrow=n, ncol=n, userdata=alturas.ravel().tolist())
        piso = next(g for g in spec.geoms if g.name == "floor")
        piso.type = mujoco.mjtGeom.mjGEOM_HFIELD
        piso.hfieldname = hf.name
        piso.pos = [0, 0, -0.04]
    return spec.compile()


def medir(m: mujoco.MjModel, lote: int, pasos: int = 20) -> float:
    d = mujoco.MjData(m)
    mujoco.mj_resetDataKeyframe(m, d, mujoco.mj_name2id(m, mujoco.mjtObj.mjOBJ_KEY, "stand"))
    mujoco.mj_forward(m, d)
    mx, dx = mjx.put_model(m), mjx.put_data(m, d)
    rng = jax.random.PRNGKey(0)
    datos = jax.vmap(lambda k: dx.replace(qpos=dx.qpos.at[7:].add(0.02 * jax.random.normal(k, (m.nq - 7,)))))(
        jax.random.split(rng, lote))
    ctrl0 = jnp.asarray(d.ctrl)

    @jax.jit
    def paso_control(datos, k):
        ctrl = ctrl0 + 0.1 * jax.random.normal(k, (lote, m.nu))

        def uno(dd, c):
            dd = dd.replace(ctrl=c)
            return jax.lax.fori_loop(0, SUBPASOS, lambda _, x: mjx.step(mx, x), dd)
        return jax.vmap(uno)(datos, ctrl)

    claves = jax.random.split(rng, pasos + 1)
    datos = paso_control(datos, claves[0]); jax.block_until_ready(datos)        # compilar
    t = time.time()
    for i in range(pasos):
        datos = paso_control(datos, claves[i + 1])
    jax.block_until_ready(datos)
    alturas = np.asarray(datos.qpos[:, 2])
    assert np.isfinite(alturas).all(), "la simulación dio NaN"
    return lote * pasos / (time.time() - t)


def medir_rayos(m: mujoco.MjModel, lote: int) -> float:
    d = mujoco.MjData(m)
    mujoco.mj_resetDataKeyframe(m, d, mujoco.mj_name2id(m, mujoco.mjtObj.mjOBJ_KEY, "stand"))
    mujoco.mj_forward(m, d)
    mx, dx = mjx.put_model(m), mjx.put_data(m, d)
    dx = mjx.forward(mx, dx)
    datos = jax.vmap(lambda _: dx)(jnp.arange(lote))
    dirs = jnp.asarray(np.array([[np.cos(a) * 0.5, np.sin(a) * 0.5, -1.0] for a in np.linspace(-0.6, 0.6, 12)]))

    @jax.jit
    def rayos(datos):
        def uno(dd):
            origen = dd.xpos[1]
            return jax.vmap(lambda v: mjx.ray(mx, dd, origen, v / jnp.linalg.norm(v))[0])(dirs)
        return jax.vmap(uno)(datos)
    r = rayos(datos); jax.block_until_ready(r)
    t = time.time()
    for _ in range(20):
        r = rayos(datos)
    jax.block_until_ready(r)
    print(f"    rayos de ejemplo (m): {np.round(np.asarray(r[0][:4]), 3)}")
    return lote * 20 / (time.time() - t)


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--lotes", type=int, nargs="+", default=[128, 512, 1024, 2048, 4096])
    a = ap.parse_args()
    print("JAX", jax.__version__, "| dispositivos:", jax.devices(), "| MuJoCo", mujoco.__version__)
    for variante in ("original", "solo_pies", "terreno"):
        print(f"\n== {variante}")
        try:
            m = modelo(variante)
            mjx.put_model(m)
        except Exception as e:                                       # noqa: BLE001
            print("  NO SOPORTADO:", str(e).splitlines()[0][:300])
            continue
        for lote in a.lotes:
            try:
                print(f"  lote {lote:5d}: {medir(m, lote):9.0f} pasos de control/s", flush=True)
            except Exception as e:                                   # noqa: BLE001
                print(f"  lote {lote:5d}: FALLA ({type(e).__name__}: {str(e).splitlines()[0][:200]})", flush=True)
                if "RESOURCE_EXHAUSTED" in str(e) or "memory" in str(e).lower():
                    break
        if variante == "terreno":
            try:
                print(f"  rayos mjx.ray, lote 1024: {medir_rayos(m, 1024):.0f} robots/s (12 rayos cada uno)")
            except Exception:                                        # noqa: BLE001
                print("  rayos: FALLA"); traceback.print_exc(limit=2)


if __name__ == "__main__":
    main()
