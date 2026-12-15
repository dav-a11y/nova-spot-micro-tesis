#!/usr/bin/env python3
"""Evalúa una copia de la política en N episodios con torque, masa y fricción al azar (2-dic-2026).
Uso: evaluar_postura.py <modo> <policy.zip> [--episodios 50] [--estocastica] [--torque X]"""
import argparse
import numpy as np
from stable_baselines3 import PPO
import postura_env as P

ap = argparse.ArgumentParser()
ap.add_argument("modo"); ap.add_argument("copia")
ap.add_argument("--episodios", type=int, default=50); ap.add_argument("--semilla", type=int, default=1000)
ap.add_argument("--estocastica", action="store_true"); ap.add_argument("--torque", type=float)
ap.add_argument("--detalle", action="store_true")
a = ap.parse_args()
m = PPO.load(a.copia, device="cpu")
res = []
for i in range(a.episodios):
    env = P.PosturaEnv(a.modo, seed=a.semilla + i, torque=a.torque)
    o, _ = env.reset(seed=a.semilla + i)
    while True:
        o, r, te, tr, info = env.step(m.predict(o, deterministic=not a.estocastica)[0])
        if te or tr:
            break
    estado = "caida" if te else ("exito" if info["exito"] else "no")
    res.append((estado, env.tau, info["altura"], env.peor_inclinacion))
    if a.detalle:
        print(a.semilla + i, estado, f"tau={env.tau:.2f} h={info['altura']:.3f} incl={env.peor_inclinacion:.2f}")
e = [r[0] for r in res]
print(f"{a.modo} {a.copia}: éxito {100*e.count('exito')/len(e):.0f} %, caídas {100*e.count('caida')/len(e):.0f} %, "
      f"altura final media {np.mean([r[2] for r in res]):.3f} m ({len(e)} episodios)")
