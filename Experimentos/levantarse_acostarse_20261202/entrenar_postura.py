#!/usr/bin/env python3
"""Entrena con PPO la política de levantarse o la de acostarse (2-dic-2026). Solo simulación.

Guarda en ppo_<modo>/:
  intermedias/policy_<pasos>.zip   una copia cada --guardar-cada pasos (para el visor en vivo y los videos)
  epocas.csv                       por época (cada actualización de PPO): premios y castigos promedio por
                                   episodio, recompensa total, porcentaje de éxito y pérdidas de la red
  policy.zip, metadata.json        la política final
Ejemplo:  ../../.venv-mujoco/bin/python entrenar_postura.py levantarse --pasos 3000000
"""
import argparse
import csv
import json
import time
from pathlib import Path

import numpy as np
import torch

torch.set_num_threads(1)
from stable_baselines3 import PPO
from stable_baselines3.common.callbacks import BaseCallback
from stable_baselines3.common.vec_env import SubprocVecEnv, VecMonitor

import postura_env as P

HERE = Path(__file__).resolve().parent


class Epocas(BaseCallback):
    """Una fila de epocas.csv por época con el promedio de los episodios terminados en ella."""

    def __init__(self, salida, guardar_cada):
        super().__init__()
        self.salida, self.guardar_cada, self.epoca = salida, guardar_cada, 0
        self.eps, self.ultimo_guardado = [], 0
        self.f = (salida / "epocas.csv").open("w", newline="")
        self.w = csv.writer(self.f)
        self.w.writerow(["epoca", "pasos", "episodios", "recompensa", "exito", *P.TERMINOS,
                         "perdida_politica", "perdida_valor", "entropia", "kl", "segundos"])
        self.t0 = time.time()

    def _on_step(self):
        for info in self.locals["infos"]:
            if "terminos" in info:
                self.eps.append((info["episode"]["r"] if "episode" in info else sum(info["terminos"].values()),
                                 info["exito"], info["terminos"]))
        n = self.num_timesteps // self.guardar_cada
        if n != self.ultimo_guardado:
            self.ultimo_guardado = n
            self.model.save(self.salida / "intermedias" / f"policy_{self.num_timesteps:08d}")
        return True

    def _on_rollout_start(self):
        # Las pérdidas de la actualización anterior ya están en el registro de SB3.
        if self.epoca == 0 and not self.eps:
            return
        v = self.model.logger.name_to_value
        eps, self.eps = self.eps, []
        prom = lambda k: np.mean([e[2][k] for e in eps]) if eps else np.nan  # noqa: E731
        self.w.writerow([self.epoca, self.num_timesteps, len(eps),
                         np.mean([e[0] for e in eps]) if eps else np.nan,
                         np.mean([e[1] for e in eps]) if eps else np.nan,
                         *[prom(k) for k in P.TERMINOS],
                         v.get("train/policy_gradient_loss", np.nan), v.get("train/value_loss", np.nan),
                         v.get("train/entropy_loss", np.nan), v.get("train/approx_kl", np.nan),
                         round(time.time() - self.t0, 1)])
        self.f.flush()
        self.epoca += 1


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("modo", choices=("levantarse", "acostarse"))
    ap.add_argument("--pasos", type=int, default=3_000_000)
    ap.add_argument("--entornos", type=int, default=5)
    ap.add_argument("--semilla", type=int, default=1)
    ap.add_argument("--guardar-cada", type=int, default=25_000)
    a = ap.parse_args()
    out = HERE / f"ppo_{a.modo}"
    (out / "intermedias").mkdir(parents=True, exist_ok=True)

    def hacer(i):
        return lambda: P.PosturaEnv(a.modo, seed=a.semilla * 100 + i)

    venv = VecMonitor(SubprocVecEnv([hacer(i) for i in range(a.entornos)]))
    model = PPO("MlpPolicy", venv, n_steps=1024, batch_size=1024, n_epochs=10, learning_rate=3e-4,
                gamma=0.99, gae_lambda=0.95, clip_range=0.2, ent_coef=0.0, seed=a.semilla, device="cpu",
                policy_kwargs=dict(net_arch=[128, 128], log_std_init=-0.5), verbose=0)
    cb = Epocas(out, a.guardar_cada)
    model.save(out / "intermedias" / "policy_00000000")      # sin entrenar
    model.learn(a.pasos, callback=cb)
    model.save(out / "policy")
    (out / "metadata.json").write_text(json.dumps(dict(
        modo=a.modo, pasos=a.pasos, entornos=a.entornos, semilla=a.semilla, control_dt=P.CONTROL_DT,
        t_movimiento_s=P.T_MOV, t_quieto_s=P.T_QUIETO, de_pie=P.DE_PIE, acostado=P.ACOSTADO,
        escala_residual=P.ESCALA.tolist(), cambio_max=P.CAMBIO_MAX, modelo=P.MODELO.name,
        torque_Nm=[0.90, 1.20], terminos=P.TERMINOS,
        nota="Tibia 1 entrenada como las demás; en el robot físico repetirá el movimiento de la tibia 2.",
        fecha="2026-12-02"), indent=2, ensure_ascii=False))
    print("listo", out)


if __name__ == "__main__":
    main()
