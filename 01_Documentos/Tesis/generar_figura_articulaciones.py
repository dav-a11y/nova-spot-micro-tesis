#!/usr/bin/env python3
"""Foto del robot con sus articulaciones señaladas (17-nov-2026).

Fuente de la foto: 10_Historial/Curso_y_seguimiento/Github/evidencias/2026-09-07/1.jpeg (registro del 7-sep-2026).
Se ve el lado izquierdo del robot: pata 2 (delantera izquierda) y pata 4 (trasera izquierda).
"""
from pathlib import Path

import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt  # noqa: E402
from matplotlib import font_manager  # noqa: E402
from PIL import Image  # noqa: E402

AQUI = Path(__file__).resolve().parent
FOTO = AQUI.parents[1] / "10_Historial/Curso_y_seguimiento/Github/evidencias/2026-09-07/1.jpeg"
SALIDA = AQUI / "Figures" / "Resultados" / "robot_articulaciones.png"
for f in Path("/usr/share/texmf/fonts/opentype/public/tex-gyre").glob("texgyrepagella-*.otf"):
    font_manager.fontManager.addfont(str(f))
plt.rcParams.update({"font.family": "TeX Gyre Pagella", "font.size": 10})

im = Image.open(FOTO).crop((0, 380, 720, 950))
fig, ax = plt.subplots(figsize=(7.0, 5.3))
ax.imshow(im)
ax.set_axis_off()
caja = dict(boxstyle="round,pad=0.3", fc="white", ec="black", lw=0.7)
flecha = dict(arrowstyle="-|>", color="#d62020", lw=1.6, shrinkA=0, shrinkB=2)
punto = dict(s=34, facecolors="white", edgecolors="#d62020", linewidths=1.6, zorder=5)

marcas = [  # (texto, punto en la foto, posición del rótulo)
    ("Coxa (abducción)\nservo junto al cuerpo", (392, 152), (585, 30)),
    ("Fémur (cadera)\neje del muslo", (446, 168), (640, 140)),
    ("Tibia (rodilla)", (443, 323), (640, 300)),
    ("Pata 2\ndelantera izquierda", (395, 400), (150, 520)),
    ("Pata 4\ntrasera izquierda", (520, 330), (640, 440)),
    ("Frente del robot", (270, 120), (60, 30)),
]
for texto, (x, y), (tx, ty) in marcas:
    ax.scatter([x], [y], **punto)
    ax.annotate(texto, (x, y), (tx, ty), ha="center", va="center", bbox=caja, arrowprops=flecha,
                fontsize=9.5)
fig.tight_layout(pad=0.2)
fig.savefig(SALIDA, dpi=250, facecolor="white")
print(SALIDA)
