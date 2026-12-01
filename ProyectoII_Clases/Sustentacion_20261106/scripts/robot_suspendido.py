"""Ilustración: Spot Micro suspendido en un soporte para probar los modos de locomoción."""
import sys
import numpy as np
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
from matplotlib.patches import FancyBboxPatch, Circle, Rectangle, Polygon, Ellipse, FancyArrowPatch

AZUL = "#1F3864"
ROJO = "#B2203A"
AMARILLO = "#F2C200"
AMARILLO_O = "#C99F00"
NEGRO = "#222428"
METAL = "#8A93A3"
METAL_O = "#5F6878"
PISO = "#C9A27A"

salida = sys.argv[1]
W, H = 100, 70
fig = plt.figure(figsize=(10, 7), dpi=220)
ax = fig.add_axes([0, 0, 1, 1])
ax.set_xlim(0, W); ax.set_ylim(0, H); ax.set_aspect("equal"); ax.axis("off")

# ---------- piso ----------
ax.add_patch(Rectangle((4, 4), 92, 4, fc=PISO, ec="none", zorder=1))
for x in np.arange(6, 96, 9):
    ax.plot([x, x + 3], [8, 4], color="#B08860", lw=1, zorder=1.1)

# ---------- soporte (pórtico) ----------
def viga(x0, y0, x1, y1, w=2.2):
    ax.plot([x0, x1], [y0, y1], color=METAL_O, lw=w * 6 + 2, solid_capstyle="butt", zorder=2)
    ax.plot([x0, x1], [y0, y1], color=METAL, lw=w * 6, solid_capstyle="butt", zorder=2.1)

for xp in (12, 88):
    viga(xp, 8, xp, 62)
    ax.add_patch(Rectangle((xp - 5, 7.2), 10, 1.6, fc=METAL_O, ec="none", zorder=2.2))
viga(10.5, 61, 89.5, 61)
# refuerzos diagonales
viga(12, 50, 20, 61, 1.0)
viga(88, 50, 80, 61, 1.0)

# ---------- robot (vista lateral, mirando a la derecha) ----------
bx0, bx1, by0, by1 = 26, 74, 40, 49
# cuerdas / correas de suspensión
for xc in (34, 66):
    ax.plot([xc, xc], [61, by1 + 0.3], color=AZUL, lw=2.6, zorder=3)
    ax.add_patch(Rectangle((xc - 1.2, 58.8), 2.4, 1.2, fc=NEGRO, ec="none", zorder=3.1))
    ax.add_patch(Rectangle((xc - 2.2, by1 - 0.6), 4.4, 1.6, fc=AZUL, ec="none", zorder=6))

# cuerpo
ax.add_patch(FancyBboxPatch((bx0, by0), bx1 - bx0, by1 - by0,
                            boxstyle="round,pad=0,rounding_size=3",
                            fc=AMARILLO, ec=AMARILLO_O, lw=1.5, zorder=5))
# franja negra lateral
ax.add_patch(Polygon([(bx0 + 10, by0 + 3.2), (bx1 - 12, by0 + 3.2), (bx1 - 8, by0 + 5.6),
                      (bx0 + 14, by0 + 5.6)], closed=True, fc=NEGRO, ec="none", zorder=5.1))
# cabeza (frente con "ojos")
ax.add_patch(FancyBboxPatch((bx1 - 2, by0 + 0.6), 7, by1 - by0 - 1.2,
                            boxstyle="round,pad=0,rounding_size=2.5",
                            fc=AMARILLO, ec=AMARILLO_O, lw=1.5, zorder=4.9))
ax.add_patch(FancyBboxPatch((bx1 + 1.6, by0 + 2.4), 2.6, by1 - by0 - 4.8,
                            boxstyle="round,pad=0,rounding_size=1",
                            fc=NEGRO, ec="none", zorder=5.2))


def pata(xh, yh, a_fem, a_tib, delante=True):
    """a_fem, a_tib: ángulos (grados) respecto a la vertical, positivo hacia adelante."""
    z = 7 if delante else 4
    alpha = 1.0 if delante else 0.55
    lf, lt = 10.5, 11.5
    af, at = np.radians(a_fem), np.radians(a_tib)
    xk, yk = xh + lf * np.sin(af), yh - lf * np.cos(af)
    xp, yp = xk + lt * np.sin(at), yk - lt * np.cos(at)
    ax.plot([xh, xk], [yh, yk], color=NEGRO, lw=11, solid_capstyle="round", zorder=z, alpha=alpha)
    ax.plot([xh, xk], [yh, yk], color=AMARILLO, lw=5, solid_capstyle="round", zorder=z + 0.1,
            alpha=alpha)
    ax.plot([xk, xp], [yk, yp], color=NEGRO, lw=7, solid_capstyle="round", zorder=z, alpha=alpha)
    ax.add_patch(Circle((xh, yh), 2.6, fc=NEGRO, ec="none", zorder=z + 0.2, alpha=alpha))
    ax.add_patch(Circle((xh, yh), 1.0, fc=METAL, ec="none", zorder=z + 0.3, alpha=alpha))
    ax.add_patch(Circle((xk, yk), 1.6, fc=NEGRO, ec="none", zorder=z + 0.2, alpha=alpha))
    ax.add_patch(Circle((xp, yp), 1.4, fc=NEGRO, ec="none", zorder=z + 0.2, alpha=alpha))
    return xp, yp


# patas traseras (al fondo, en otra fase) y delanteras (al frente)
pata(bx0 + 7, by0 + 2, 18, -22, delante=False)
pata(bx1 - 6, by0 + 2, -8, -12, delante=False)
pie_t = pata(bx0 + 5, by0 + 2, -14, 8, delante=True)
pie_d = pata(bx1 - 8, by0 + 2, 26, -14, delante=True)

# trayectorias del pie (elipses discontinuas) con flecha de sentido
for (xp, yp), dx in ((pie_t, 3.5), (pie_d, -3.0)):
    cx, cy = xp + dx, yp + 1.4
    ax.add_patch(Ellipse((cx, cy), 13, 4.6, fc="none", ec=ROJO, lw=2, ls=(0, (4, 3)), zorder=8))
    ax.add_patch(FancyArrowPatch((cx - 1.5, cy + 2.3), (cx + 1.8, cy + 2.3),
                                 arrowstyle="-|>", mutation_scale=16, color=ROJO, lw=2, zorder=8))

# separación con el piso
yp_min = min(pie_t[1], pie_d[1]) - 1.4
xg = 84
ax.add_patch(FancyArrowPatch((xg, 8.3), (xg, yp_min), arrowstyle="<|-|>", mutation_scale=14,
                             color=AZUL, lw=1.8, zorder=8))
ax.plot([pie_d[0] + 2, xg + 1.5], [yp_min, yp_min], color=AZUL, lw=1.2, ls=":", zorder=8)

# ---------- rótulos (máximo 2 palabras) ----------
def rotulo(x, y, t, ha="center", c=AZUL, s=15):
    ax.text(x, y, t, ha=ha, va="center", color=c, fontsize=s, weight="bold",
            family="DejaVu Serif", zorder=9,
            bbox=dict(boxstyle="round,pad=0.25", fc="white", ec="none", alpha=0.85))

rotulo(50, 65.5, "Soporte")
rotulo(50, 54.5, "Robot suspendido")
rotulo(xg - 2, (8.3 + yp_min) / 2, "Sin contacto", ha="right", s=13)
rotulo(pie_t[0] + 3.5, pie_t[1] - 4.6, "Trayectoria pie", c=ROJO, s=13)

fig.savefig(salida, dpi=220, transparent=True)
fig.savefig(salida.replace(".png", "_fondo_blanco.png"), dpi=220, facecolor="white")
