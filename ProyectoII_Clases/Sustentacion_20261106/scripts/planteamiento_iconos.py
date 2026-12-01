"""Diapositiva 6 (Planteamiento del problema) con íconos en vez de texto."""
import sys
import numpy as np
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
from matplotlib.patches import FancyBboxPatch, Circle, Rectangle, Polygon, Wedge
from PIL import Image

AZUL = "#1F3864"
ROJO = "#B2203A"
GRIS = "#8A93A3"
GRIS_C = "#D9DEE6"
BORDE = "#3A3A3A"

foto, salida = sys.argv[1], sys.argv[2]

W, H = 130, 60
fig = plt.figure(figsize=(13, 6), dpi=220)
ax = fig.add_axes([0, 0, 1, 1])
ax.set_xlim(0, W); ax.set_ylim(0, H); ax.set_aspect("equal"); ax.axis("off")

# ---------- foto ----------
img = Image.open(foto)
img = img.crop((0, 40, 720, 1240))  # robot, proporción 0,6
fx0, fx1, fy0, fy1 = 2, 30, 56 - 28 / 0.6, 56
ax.imshow(np.asarray(img), extent=(fx0, fx1, fy0, fy1), zorder=1)
ax.text((fx0 + fx1) / 2, 2.6, "Nova Spot Micro del laboratorio", ha="center",
        va="center", fontsize=10, style="italic", color="#555", family="DejaVu Serif")

# ---------- tarjetas ----------
cx0, cx1 = 40, 128
alto, sep = 11.2, 2.0
ys = [56 - alto - i * (alto + sep) for i in range(4)]  # base de cada tarjeta
mids = [y + alto / 2 for y in ys]

# conectores (corchete) desde la foto
bx = 35
ax.plot([fx1, bx], [31, 31], color=ROJO, lw=2.2, zorder=2)
ax.plot([bx, bx], [mids[-1], mids[0]], color=ROJO, lw=2.2, zorder=2)
for m in mids:
    ax.annotate("", xy=(cx0, m), xytext=(bx, m),
                arrowprops=dict(arrowstyle="-|>", color=ROJO, lw=2.2,
                                mutation_scale=14), zorder=2)


def tarjeta(y, n, rotulo, dibujar):
    ax.add_patch(FancyBboxPatch((cx0, y), cx1 - cx0, alto,
                                boxstyle="round,pad=0,rounding_size=2.2",
                                fc="white", ec=BORDE, lw=1.8, zorder=3))
    m = y + alto / 2
    ax.add_patch(Circle((cx0 + 7, m), 3.6, fc=ROJO, ec="none", zorder=4))
    ax.text(cx0 + 7, m, str(n), ha="center", va="center", color="white",
            fontsize=17, weight="bold", family="DejaVu Serif", zorder=5)
    dibujar(cx0 + 22, m, 4.4)  # ícono centrado en (x, m), radio ~4.4
    ax.text(cx0 + 33, m, rotulo, ha="left", va="center", color=AZUL,
            fontsize=22, weight="bold", family="DejaVu Serif", zorder=5)


def prohibido(x, y, r):
    ax.add_patch(Circle((x, y), r, fc="none", ec=ROJO, lw=4, zorder=7))
    d = r * np.cos(np.pi / 4)
    ax.plot([x - d, x + d], [y + d, y - d], color=ROJO, lw=4, zorder=7,
            solid_capstyle="round")


def robot_dormido(x, y, r):
    z = 6
    x -= 1.5
    ax.add_patch(FancyBboxPatch((x - 4.2, y - 0.2), 7.6, 2.4,
                                boxstyle="round,pad=0,rounding_size=0.8",
                                fc=GRIS, ec="none", zorder=z))
    ax.add_patch(FancyBboxPatch((x - 5.8, y + 0.6), 2.2, 2.0,
                                boxstyle="round,pad=0,rounding_size=0.5",
                                fc=GRIS, ec="none", zorder=z))
    for px in (-3.3, -1.6, 1.2, 2.8):
        ax.plot([x + px, x + px + 0.7, x + px], [y - 0.1, y - 1.9, y - 3.7],
                color=GRIS, lw=3.2, solid_capstyle="round", zorder=z)
    ax.plot([x - 6.5, x + 5], [y - 4.1, y - 4.1], color=GRIS_C, lw=2, zorder=z - 1)
    for dx, dy, s in ((4.6, 2.2, 10), (5.9, 3.3, 13), (7.4, 4.3, 16)):
        ax.text(x + dx, y + dy - 0.4, "z", color=AZUL, fontsize=s, weight="bold",
                family="DejaVu Sans", ha="center", va="center", zorder=z)


def chip(x, y, r):
    z = 6
    s = 2.5
    ax.add_patch(FancyBboxPatch((x - s, y - s), 2 * s, 2 * s,
                                boxstyle="round,pad=0,rounding_size=0.6",
                                fc=AZUL, ec="none", zorder=z))
    ax.add_patch(Rectangle((x - 1.3, y - 1.3), 2.6, 2.6, fc="none", ec="white",
                           lw=1.5, zorder=z + 0.1))
    for k in np.linspace(-1.5, 1.5, 4):
        for a, b, c, d in ((x + k, x + k, y + s, y + s + 1.0),
                           (x + k, x + k, y - s, y - s - 1.0),
                           (x + s, x + s + 1.2, y + k, y + k),
                           (x - s, x - s - 1.2, y + k, y + k)):
            ax.plot([a, b], [c, d], color=AZUL, lw=2.2, zorder=z)
    prohibido(x, y, 4.6)


def engranaje(x, y, r):
    z = 6
    n, ro, ri = 8, 4.6, 3.5
    pts = []
    for i in range(n * 4):
        ang = 2 * np.pi * i / (n * 4)
        rr = ro if (i % 4) in (0, 1) else ri
        pts.append((x + rr * np.cos(ang + 0.2), y + rr * np.sin(ang + 0.2)))
    ax.add_patch(Polygon(pts, closed=True, fc=GRIS, ec="none", zorder=z))
    ax.add_patch(Circle((x, y), 2.3, fc="white", ec="none", zorder=z + 0.1))
    ax.text(x, y - 0.1, "?", ha="center", va="center", color=ROJO, fontsize=20,
            weight="bold", family="DejaVu Sans", zorder=z + 0.2)


def documento(x, y, r):
    z = 6
    w, h, f = 5.2, 6.8, 1.5
    x0, y0 = x - w / 2, y - h / 2
    ax.add_patch(Polygon([(x0, y0), (x0 + w, y0), (x0 + w, y0 + h - f),
                          (x0 + w - f, y0 + h), (x0, y0 + h)], closed=True,
                         fc="white", ec=AZUL, lw=2.2, zorder=z))
    ax.add_patch(Polygon([(x0 + w - f, y0 + h), (x0 + w - f, y0 + h - f),
                          (x0 + w, y0 + h - f)], closed=True, fc=GRIS_C,
                         ec=AZUL, lw=1.6, zorder=z))
    for i, ly in enumerate((y + 1.4, y + 0.3, y - 0.8, y - 1.9)):
        ax.plot([x0 + 0.9, x0 + w - (2.0 if i == 0 else 0.9)], [ly, ly],
                color=GRIS, lw=2, zorder=z)
    prohibido(x, y, 4.6)


items = [("Plataforma inactiva", robot_dormido),
         ("Sin electrónica", chip),
         ("Sin control", engranaje),
         ("Sin documentación", documento)]
for i, (rot, f) in enumerate(items):
    tarjeta(ys[i], i + 1, rot, f)

fig.savefig(salida, dpi=220, transparent=True)
fig.savefig(salida.replace(".png", "_fondo_blanco.png"), dpi=220, facecolor="white")
