#!/usr/bin/env python3
"""Resumen de la convergencia de las cinco marchas (campaña v31), curvas diferenciadas por color.

Redibuja «recompensa frente a pasos» desde los datos (terminos.csv y progress.csv de cada marcha) con las
mismas funciones de 06_Aprendizaje_PPO/entrenamiento_real_20261016/graficas_convergencia.py: media móvil de
100 episodios y criterio de convergencia (banda de ±2 % del recorrido alrededor del valor final).
"""
import importlib.util
from pathlib import Path

import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt  # noqa: E402

from estilo_figuras import LINEAS, aplicar, decimal  # noqa: E402

AQUI = Path(__file__).resolve().parent
SAL = AQUI / "Figures" / "Resultados" / "ppo_convergencia_resumen.png"
spec = importlib.util.spec_from_file_location(
    "gc", AQUI.parents[1] / "06_Aprendizaje_PPO/entrenamiento_real_20261016/graficas_convergencia.py")
gc = importlib.util.module_from_spec(spec)
spec.loader.exec_module(gc)
aplicar()

MARCHAS = [("gateo", "(a) Gateo"), ("paso", "(b) Paso"), ("carrera", "(c) Carrera"),
           ("trote", "(d) Trote"), ("galope", "(e) Galope")]
fig, axs = plt.subplots(3, 2, figsize=(7.0, 7.4))
for idx, (ax, (m, titulo)) in enumerate(zip(axs.flat, MARCHAS)):
    d = gc.cargar(m)
    x = d["pasos"] / 1e6
    y = d["total"]
    i, ok, _ = gc.convergencia(d["pasos"], y)
    color = LINEAS[idx]["color"]
    ax.plot(x, y, color=color, alpha=0.24, lw=0.65)
    ax.plot(x, gc.media_movil(y), color=color, lw=1.7)
    if ok:
        ax.axvline(x[i], color="black", ls=(0, (4, 2)), lw=1.0)
        nota = f"converge en {x[i]:.2f} M".replace(".", ",")
    else:
        nota = "no converge"
    ax.set_title(titulo, loc="left")
    ax.set_title(nota, loc="right", fontsize=9.5)
    ax.set_xlabel("Pasos de entrenamiento (millones)")
    ax.set_ylabel("Recompensa por episodio")
    lo = gc.media_movil(y).min()
    ax.set_ylim(lo - 0.15 * abs(lo), max(y.max(), 0) + 0.05 * abs(lo))
    decimal(ax, "x")
    print(m, nota)
ax = axs.flat[-1]
ax.set_axis_off()
ax.plot([], [], color="0.65", alpha=0.55, lw=1.3, label="Recompensa de cada episodio")
ax.plot([], [], color=LINEAS[0]["color"], lw=1.7, label="Media móvil (color por marcha)")
ax.plot([], [], color="black", ls=(0, (4, 2)), lw=1.0, label="Punto de convergencia\n(banda de ±2 % del recorrido)")
ax.legend(loc="center", fontsize=9.5)
fig.tight_layout(h_pad=1.0)
fig.savefig(SAL, dpi=250)
print(SAL)
