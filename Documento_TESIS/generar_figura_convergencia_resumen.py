#!/usr/bin/env python3
"""Resumen de la convergencia de las cinco marchas (17-nov-2026): reúne en una figura el panel
«recompensa frente a pasos» de las gráficas de convergencia de la campaña v31
(Figures/Resultados/ppo_convergencia_<marcha>.png, generadas por graficas_convergencia.py)."""
from pathlib import Path

import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt  # noqa: E402
from PIL import Image  # noqa: E402

DIR = Path(__file__).resolve().parent / "Figures" / "Resultados"
MARCHAS = [("gateo", "Gateo: converge en 0,89 M de pasos"), ("paso", "Paso: 0,95 M"),
           ("carrera", "Carrera: 1,23 M"), ("trote", "Trote: 2,06 M"),
           ("galope", "Galope: no converge en 5 M")]

fig, axs = plt.subplots(3, 2, figsize=(7.2, 7.6))
for ax, (m, titulo) in zip(axs.flat, MARCHAS):
    im = Image.open(DIR / f"ppo_convergencia_{m}.png")
    w, h = im.size
    ax.imshow(im.crop((0, int(h * 0.075), w // 2, int(h * 0.355))))
    ax.set_axis_off()
    ax.set_title(titulo, loc="left", fontsize=9.5)
ax = axs.flat[-1]
ax.set_axis_off()
ax.text(0.02, 0.6, "Eje horizontal: millones de pasos.\nTono claro: recompensa de cada episodio.\nTono oscuro: media móvil de 100 episodios.\n"
        "Línea discontinua: punto de convergencia\n(banda de ±2 % del recorrido).", fontsize=8.5,
        va="center", transform=ax.transAxes)
fig.tight_layout()
fig.savefig(DIR / "ppo_convergencia_resumen.png", dpi=220, facecolor="white")
print("ppo_convergencia_resumen.png")
