#!/usr/bin/env python3
"""Diagrama de bloques del control PPO residual de las marchas (3-dic-2026).

Arriba: entrenamiento en MuJoCo. Abajo: ejecución en el robot real (PC + Arduino Uno + PCA9685), un ciclo
cada 30 ms. Los valores salen del código: entrenar_ppo_real.py (observación de 22 valores, residual ±0,08 rad,
cambio ≤0,02 rad por paso, coxas sin residual, recompensa) y ejecutar_politica_robot.py (conversión a grados,
topes, modo @ del firmware: ±45° de la base y 3° por línea).

Uso:  python diagrama_ppo_residual.py [--salida carpeta]   -> diagrama_ppo_residual.png y .svg
"""
from __future__ import annotations

import argparse
from pathlib import Path

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
from matplotlib.patches import FancyArrowPatch, FancyBboxPatch

AZUL, DORADO, ROJO, GRIS = "#0b2f5b", "#c9a227", "#b22222", "#555555"
FONDO_SIM, FONDO_REAL = "#eef3fa", "#fbf6e6"
plt.rcParams.update({"font.family": "serif", "font.serif": ["Times New Roman", "Liberation Serif", "DejaVu Serif"],
                     "mathtext.fontset": "stix"})


def caja(ax, x, y, w, h, titulo, texto="", color=AZUL, relleno="white", tam=13):
    ax.add_patch(FancyBboxPatch((x - w / 2, y - h / 2), w, h, boxstyle="round,pad=0.012,rounding_size=0.12",
                                fc=relleno, ec=color, lw=2.2, zorder=3))
    if texto:
        ax.text(x, y + h / 2 - 0.28, titulo, ha="center", va="top", fontsize=tam, weight="bold", color=color, zorder=4)
        ax.text(x, y - 0.18, texto, ha="center", va="center", fontsize=tam - 2.5, color="black", zorder=4,
                linespacing=1.35)
    else:
        ax.text(x, y, titulo, ha="center", va="center", fontsize=tam, weight="bold", color=color, zorder=4)


def flecha(ax, a, b, texto="", color=AZUL, lado=(0, 0.22), curva=0.0, tam=11.5, ha="center"):
    ax.add_patch(FancyArrowPatch(a, b, arrowstyle="-|>", mutation_scale=20, lw=2, color=color, zorder=2,
                                 connectionstyle=f"arc3,rad={curva}", shrinkA=2, shrinkB=2))
    if texto:
        ax.text((a[0] + b[0]) / 2 + lado[0], (a[1] + b[1]) / 2 + lado[1], texto, ha=ha, va="center",
                fontsize=tam, color=color, zorder=5)


def poli(ax, puntos, texto="", color=AZUL, pos=None, tam=11.5, ha="center"):
    xs, ys = zip(*puntos)
    ax.plot(xs[:-1], ys[:-1], color=color, lw=2, zorder=2, solid_capstyle="round")
    flecha(ax, puntos[-2], puntos[-1], color=color)
    if texto:
        ax.text(*pos, texto, ha=ha, va="center", fontsize=tam, color=color, zorder=5)


def dibujar():
    fig, ax = plt.subplots(figsize=(16, 9))
    ax.set_xlim(0, 16)
    ax.set_ylim(-0.1, 9)
    ax.axis("off")
    fig.patch.set_facecolor("white")

    ax.text(8, 8.65, "CONTROL PPO RESIDUAL DE LA MARCHA", ha="center", fontsize=22, weight="bold", color=AZUL)
    ax.plot([0.4, 15.6], [8.3, 8.3], color=DORADO, lw=3)

    # --- Franja superior: entrenamiento en simulación ---------------------------------------------------------
    ax.add_patch(FancyBboxPatch((0.4, 5.75), 15.2, 2.35, boxstyle="round,pad=0,rounding_size=0.15",
                                fc=FONDO_SIM, ec="none", zorder=0))
    ax.text(0.6, 7.92, "1. ENTRENAMIENTO EN SIMULACIÓN (MuJoCo)", fontsize=13, weight="bold", color=AZUL, va="center")
    caja(ax, 2.6, 6.75, 3.6, 1.45, "Aleatorización",
         "retardo del servo 60–120 ms\nganancia ±5 %, sesgo del sensor ±1°\nruido de 1° en los ángulos")
    caja(ax, 7.0, 6.75, 3.6, 1.45, "Modelo MuJoCo del robot",
         "actuadores identificados\ncon los sensores reales\n(tibia 1 sin fuerza)")
    caja(ax, 11.3, 6.75, 3.3, 1.45, "Recompensa  $r_t$",
         "$1 + 18\\,\\Delta x - 8(\\phi^2+\\theta^2)$\n$-\\,25(h-0{,}235)^2 - 0{,}25\\|e_q\\|^2$\n$-\\,0{,}04\\|\\Delta q\\|^2$")
    caja(ax, 14.45, 6.75, 2.0, 1.45, "PPO", "actualiza\n$\\theta$ del\nactor y\ncrítico", color=ROJO, tam=13)
    flecha(ax, (4.4, 6.75), (5.2, 6.75))
    flecha(ax, (8.8, 6.75), (9.65, 6.75), "estado\ndel cuerpo", lado=(0, 0.42), tam=10)
    flecha(ax, (12.95, 6.75), (13.45, 6.75))

    # --- Franja inferior: ejecución en el robot -----------------------------------------------------------------
    ax.add_patch(FancyBboxPatch((0.4, 0.0), 15.2, 5.5, boxstyle="round,pad=0,rounding_size=0.15",
                                fc=FONDO_REAL, ec="none", zorder=0))
    ax.text(0.6, 5.3, "2. EJECUCIÓN EN EL ROBOT (un ciclo cada 30 ms)", fontsize=13, weight="bold", color=AZUL,
            va="center")

    # Fila de control (y = 4.05)
    caja(ax, 2.35, 3.75, 3.3, 1.35, "Generador de marcha",
         "$q_{nom}(\\varphi)$: gateo, paso,\ntrote, galope, pace")
    caja(ax, 7.0, 3.65, 3.6, 1.75, "Actor  $\\pi_\\theta$",
         "red MLP 64 × 64 (tanh)\nsalida $a\\in[-1,1]^{12}$\n$\\Delta q = $ cambio ≤ 0,02 rad/paso\nhacia $0{,}08\\,a$; coxas en 0",
         color=ROJO)
    ax.add_patch(plt.Circle((10.0, 3.75), 0.32, fc="white", ec=AZUL, lw=2.2, zorder=3))
    ax.text(10.0, 3.76, "+", ha="center", va="center", fontsize=22, color=AZUL, zorder=4)
    caja(ax, 13.6, 3.75, 3.2, 1.35, "Conversión a servo",
         "signos y calibración por pata\ntopes de cada canal  →  12 grados")

    # Fila física (y = 1.45)
    caja(ax, 13.4, 1.25, 3.6, 1.45, "Arduino Uno + PCA9685",
         "±45° de la base, 3° por línea\nPWM a los 12 servos MG996R")
    caja(ax, 9.1, 1.25, 3.0, 1.45, "Robot", "fémures y tibias\nsiguen la orden\n(≈ 90 ms de retardo)")
    caja(ax, 4.6, 1.25, 3.9, 1.45, "Sensores",
         "potenciómetros (CD74HC4067)\nencoders AS5600 (TCA9548A)\nsin sensor → orden retrasada")

    # Flechas del lazo
    poli(ax, [(2.35, 3.07), (2.35, 2.62), (10.0, 2.62), (10.0, 3.43)], "$q_{nom}$", pos=(5.8, 2.42))
    flecha(ax, (8.8, 3.75), (9.68, 3.75), "$\\Delta q$", lado=(0, 0.25), tam=14)
    flecha(ax, (10.32, 3.75), (12.0, 3.75))
    ax.text(11.1, 4.1, "$q^* = q_{nom} + \\Delta q$", ha="center", fontsize=13, color=AZUL)
    flecha(ax, (13.4, 3.07), (13.4, 1.98), "grados\nde servo", lado=(0.75, 0), tam=10.5)
    flecha(ax, (11.6, 1.25), (10.6, 1.25))
    flecha(ax, (7.6, 1.25), (6.55, 1.25), "ángulos", lado=(0, 0.25), tam=10.5)
    poli(ax, [(2.65, 1.25), (0.8, 1.25), (0.8, 4.78), (6.4, 4.78), (6.4, 4.53)], color=GRIS)
    ax.text(0.95, 4.98, "observación  $o_t$ (22 valores):  8 ángulos de fémur y tibia − postura de pie,  "
            "$\\sin\\varphi,\\ \\cos\\varphi$,  $\\Delta q_{t-1}/0{,}08$", fontsize=11.5, color=GRIS, va="center")
    # fase de la marcha hacia el actor
    poli(ax, [(4.0, 3.95), (5.2, 3.95)], "", )
    ax.text(4.6, 4.15, "fase $\\varphi$", ha="center", fontsize=11, color=AZUL)

    # Enlace entre las dos franjas: la política entrenada pasa al robot
    poli(ax, [(14.45, 6.02), (14.45, 5.62), (12.0, 5.62), (12.0, 4.85), (7.6, 4.85), (7.6, 4.53)], color=ROJO)
    ax.text(10.7, 5.78, "política entrenada  $\\pi_\\theta$  (policy.zip)", ha="center", fontsize=11.5, color=ROJO)

    ax.text(15.55, 0.22, "La red solo corrige la marcha base: si $\\Delta q = 0$ el robot ejecuta la marcha nominal.",
            ha="right", fontsize=11, style="italic", color=GRIS)
    return fig


def main():
    p = argparse.ArgumentParser()
    p.add_argument("--salida", type=Path, default=Path(__file__).resolve().parent.parent / "figuras")
    a = p.parse_args()
    a.salida.mkdir(parents=True, exist_ok=True)
    fig = dibujar()
    for ext in ("png", "svg"):
        fig.savefig(a.salida / f"diagrama_ppo_residual.{ext}", dpi=200, bbox_inches="tight", facecolor="white")
    print("Guardado en", a.salida)


if __name__ == "__main__":
    main()
