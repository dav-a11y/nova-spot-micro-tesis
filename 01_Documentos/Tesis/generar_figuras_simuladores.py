#!/usr/bin/env python3
"""Figuras del robot en los simuladores (17-nov-2026).

simuladores_robot.png: el robot en Gazebo (captura del 7-sep-2026) y en MuJoCo con las medidas
del robot real (render de nova_sm3_real.xml en la postura stand).
secuencias_simuladores.png: cuadros del gateo nominal en Gazebo y del trote con la política PPO
v32 (semilla 9209) en MuJoCo, tomados de 09_Videos/gif/gazebo_gateo_nominal.gif y 09_Videos/gif/mujoco_trote_ppo_v32.gif.
"""
from pathlib import Path

import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt  # noqa: E402
from PIL import Image  # noqa: E402

AQUI = Path(__file__).resolve().parent
DIR = AQUI / "Figures" / "Simulacion"
GIF = AQUI.parents[1] / "09_Videos" / "gif"


def cuadros(gif, n, recorte):
    im = Image.open(gif)
    total = im.n_frames
    out = []
    for k in range(n):
        im.seek(int(total * (k + 0.5) / n))
        out.append(im.convert("RGB").crop(recorte))
    return out


def robot():
    fig, axs = plt.subplots(1, 2, figsize=(7.2, 2.9))
    g = Image.open(DIR / "gazebo_modelo.png")
    w, h = g.size
    axs[0].imshow(g.crop((int(w * .22), int(h * .33), int(w * .78), int(h * .80))))
    m = Image.open(DIR / "mujoco_modelo_real.png")
    w, h = m.size
    axs[1].imshow(m.crop((int(w * .22), int(h * .18), int(w * .78), int(h * .82))))
    for ax, t in zip(axs, ["a) Gazebo (controlador de ROS~2)", "b) MuJoCo (medidas del robot real)"]):
        ax.set_axis_off()
        ax.set_title(t.replace("~", " "), loc="left", fontsize=9.5)
    fig.tight_layout()
    fig.savefig(DIR / "simuladores_robot.png", dpi=220, facecolor="white")
    plt.close(fig)


def secuencias():
    gz = cuadros(GIF / "gazebo_gateo_nominal.gif", 4, (115, 160, 425, 370))
    mj = cuadros(GIF / "mujoco_trote_ppo_v32.gif", 4, (150, 120, 520, 393))
    fig, axs = plt.subplots(2, 4, figsize=(7.2, 3.6))
    for j, im in enumerate(gz):
        axs[0, j].imshow(im)
    for j, im in enumerate(mj):
        axs[1, j].imshow(im)
    for ax in axs.flat:
        ax.set_axis_off()
    axs[0, 0].set_title("a) Gazebo: gateo nominal", loc="left", fontsize=9.5)
    axs[1, 0].set_title("b) MuJoCo: trote con la política PPO", loc="left", fontsize=9.5)
    fig.tight_layout(h_pad=0.8, w_pad=0.3)
    fig.savefig(DIR / "secuencias_simuladores.png", dpi=220, facecolor="white")
    plt.close(fig)


if __name__ == "__main__":
    robot()
    secuencias()
    print("Figuras de los simuladores en", DIR)
