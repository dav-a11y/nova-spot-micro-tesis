#!/usr/bin/env python3
"""Plano acotado del Nova Spot Micro (17-nov-2026): vista lateral y vista superior.

Cotas medidas en el robot (Tabla de geometría del capítulo 12 y nova_sm3_real.xml):
fémur 108 mm, tibia hasta la punta del pie 155 mm, desplazamiento lateral de la coxa 35 mm,
separación de caderas 190 mm (delante-detrás) y 77 mm (izquierda-derecha), largo del cuerpo 265 mm.
El alto y el ancho del cuerpo se dibujan con las cajas del modelo (75 x 120 mm) y no se acotan.
La pata se dibuja en una postura de referencia: fémur a 30° de la vertical y pie bajo la cadera.
"""
from pathlib import Path

import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt  # noqa: E402
import numpy as np  # noqa: E402
from matplotlib import font_manager  # noqa: E402
from matplotlib.patches import Circle, Rectangle  # noqa: E402

AQUI = Path(__file__).resolve().parent
SALIDA = AQUI / "Figures" / "Resultados" / "plano_acotado_robot.png"
for f in Path("/usr/share/texmf/fonts/opentype/public/tex-gyre").glob("texgyrepagella-*.otf"):
    font_manager.fontManager.addfont(str(f))
plt.rcParams.update({"font.family": "TeX Gyre Pagella", "font.size": 9})

FEMUR, TIBIA, COXA, HX, HY, LARGO, ANCHO, ALTO = 108, 155, 35, 190, 77, 265, 120, 75
L = dict(color="black", lw=1.1)
FINA = dict(color="black", lw=0.5)


def cota(ax, p1, p2, desplaz, texto, lado=1):
    """Cota alineada entre p1 y p2, desplazada perpendicularmente."""
    p1, p2 = np.array(p1, float), np.array(p2, float)
    d = (p2 - p1) / np.linalg.norm(p2 - p1)
    n = np.array([-d[1], d[0]]) * lado
    a, b = p1 + n * desplaz, p2 + n * desplaz
    for p, q in ((p1, a), (p2, b)):  # líneas de referencia
        ax.plot(*zip(p + n * 2, q + n * 3), **FINA)
    ax.annotate("", b, a, arrowprops=dict(arrowstyle="<|-|>", lw=0.6, color="black",
                                            shrinkA=0, shrinkB=0, mutation_scale=7))
    m = (a + b) / 2 + n * 5
    ang = np.degrees(np.arctan2(d[1], d[0]))
    if ang > 90 or ang < -90:
        ang += 180
    ax.text(*m, texto, rotation=ang, ha="center", va="center", fontsize=9,
            bbox=dict(fc="white", ec="none", pad=0.6))


def articulacion(ax, p, r=6):
    ax.add_patch(Circle(p, r, fc="white", ec="black", lw=1.0, zorder=4))
    ax.add_patch(Circle(p, 1.6, fc="black", zorder=5))


fig, (a1, a2) = plt.subplots(1, 2, figsize=(7.2, 4.2), gridspec_kw={"width_ratios": [1.25, 1]})

# ---------- vista lateral (x hacia delante a la derecha, z hacia arriba)
ang = np.radians(30)
a1.add_patch(Rectangle((-LARGO / 2, -ALTO / 2), LARGO, ALTO, fc="0.92", ec="black", lw=1.1))
for hx in (HX / 2, -HX / 2):
    cad = np.array([hx, 0.0])
    rod = cad + FEMUR * np.array([-np.sin(ang), -np.cos(ang)])
    dz = np.sqrt(TIBIA ** 2 - (cad[0] - rod[0]) ** 2)
    pie = np.array([cad[0], rod[1] - dz])
    a1.plot(*zip(cad, rod), color="black", lw=4.5, solid_capstyle="round")
    a1.plot(*zip(rod, pie), color="0.35", lw=4.5, solid_capstyle="round")
    for p in (cad, rod):
        articulacion(a1, p)
    a1.add_patch(Circle(pie, 4, fc="black"))
cad, rod = np.array([HX / 2, 0]), np.array([HX / 2, 0]) + FEMUR * np.array([-np.sin(ang), -np.cos(ang)])
pie = np.array([HX / 2, rod[1] - np.sqrt(TIBIA ** 2 - (HX / 2 - rod[0]) ** 2)])
cota(a1, cad, rod, 16, "108", lado=1)
cota(a1, rod, pie, 18, "155", lado=1)
cota(a1, (-HX / 2, 0), (HX / 2, 0), ALTO / 2 + 16, "190")
cota(a1, (-LARGO / 2, ALTO / 2), (LARGO / 2, ALTO / 2), 42, "265")
a1.axhline(pie[1] - 4, color="0.4", lw=0.8, ls=(0, (4, 3)))
a1.annotate("", (LARGO / 2 + 30, 0), (LARGO / 2 + 2, 0), arrowprops=dict(arrowstyle="-|>", lw=0.8))
a1.text(LARGO / 2 + 16, 8, "frente", ha="center", fontsize=8.5)
rc = np.array([-HX / 2, 0]) + FEMUR * np.array([-np.sin(ang), -np.cos(ang)])
caja = dict(boxstyle="round,pad=0.25", fc="white", ec="black", lw=0.6)
a1.annotate("cadera\n(articulación del fémur)", (-HX / 2 + 4, -4), (-20, -60), fontsize=8.5, ha="center",
            bbox=caja, arrowprops=dict(arrowstyle="-|>", lw=0.6, color="black"))
a1.annotate("rodilla\n(articulación de la tibia)", (rc[0] + 5, rc[1] - 3), (-40, -160), fontsize=8.5,
            ha="center", bbox=caja, arrowprops=dict(arrowstyle="-|>", lw=0.6, color="black"))
a1.set_title("(a) Vista lateral", loc="left", fontsize=10)

# ---------- vista superior (x hacia delante arriba, y a la izquierda)
a2.add_patch(Rectangle((-ANCHO / 2, -LARGO / 2), ANCHO, LARGO, fc="0.92", ec="black", lw=1.1))
for sx in (1, -1):
    for sy in (1, -1):
        cad = np.array([-sy * HY / 2, sx * HX / 2])  # (horizontal = -y, vertical = x)
        fem = cad + np.array([-sy * COXA, 0])
        a2.plot(*zip(cad, fem), color="black", lw=4.5, solid_capstyle="butt")
        a2.add_patch(Rectangle((fem[0] - 7, fem[1] - 16), 14, 32, fc="0.35", ec="black", lw=0.8))
        articulacion(a2, cad, 5)
cota(a2, (-HY / 2, HX / 2), (HY / 2, HX / 2), -22, "77")
cota(a2, (HY / 2, HX / 2), (HY / 2 + COXA, HX / 2), 40, "35")
cota(a2, (ANCHO / 2 + 30, -HX / 2), (ANCHO / 2 + 30, HX / 2), 0, "190", lado=-1)
cota(a2, (-ANCHO / 2, -LARGO / 2), (-ANCHO / 2, LARGO / 2), 30, "265")
a2.annotate("", (0, LARGO / 2 + 28), (0, LARGO / 2 + 4), arrowprops=dict(arrowstyle="-|>", lw=0.8))
a2.text(0, LARGO / 2 + 36, "frente", fontsize=8.5, ha="center")
a2.text(0, 0, "cuerpo", ha="center", va="center", fontsize=9)
a2.set_title("(b) Vista superior", loc="left", fontsize=10)

for ax in (a1, a2):
    ax.set_aspect("equal")
    ax.set_axis_off()
a1.set_xlim(-175, 200)
a1.set_ylim(-275, 120)
a2.set_xlim(-140, 170)
a2.set_ylim(-160, 190)
fig.text(0.5, 0.01, "Cotas en milímetros, medidas en el robot. Postura de referencia: fémur a 30° de la vertical.",
         ha="center", fontsize=8.5)
fig.tight_layout(rect=(0, 0.04, 1, 1))
fig.savefig(SALIDA, dpi=300, facecolor="white")
print(SALIDA)
