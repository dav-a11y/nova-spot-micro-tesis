"""Estilo común de las gráficas de la tesis (17-nov-2026).

Estilo común de la tesis: letra Palatino (TeX Gyre Pagella), marco completo, marcas hacia
dentro y rejilla punteada. Las gráficas de barras usan grises; las series de líneas conservan color.
Uso:  from estilo_figuras import aplicar, BARRAS, LINEAS, decimal ; aplicar()
"""
from pathlib import Path

import matplotlib.pyplot as plt
from matplotlib import font_manager
from matplotlib.ticker import FuncFormatter

NEGRO, AMARILLO, AMARILLO_CLARO = "#171717", "#f2c400", "#ffe780"
# Barras: paleta del cuadrúpedo; la trama separa las series amarillas.
BARRAS = [dict(color=NEGRO, edgecolor="black", linewidth=0.6),
          dict(color=AMARILLO, edgecolor="black", linewidth=0.6, hatch="////"),
          dict(color=AMARILLO_CLARO, edgecolor="black", linewidth=0.6, hatch="xx")]
# Líneas: paleta accesible con trazos y marcadores distintos para separar las semillas.
LINEAS = [dict(color="#2a78d6", ls="-", marker="o"), dict(color="#eb6834", ls="--", marker="s"),
          dict(color="#1baf7a", ls=":", marker="^"), dict(color="#c58a00", ls="-.", marker="D"),
          dict(color="#b34f8c", ls=(0, (5, 1)), marker="v"), dict(color="#008c95", ls="-", marker="x"),
          dict(color="#6250d6", ls=(0, (1, 1)), marker="P"), dict(color="#e34948", ls=(0, (3, 1, 1, 1)), marker="*")]


def aplicar():
    for f in Path("/usr/share/texmf/fonts/opentype/public/tex-gyre").glob("texgyrepagella-*.otf"):
        font_manager.fontManager.addfont(str(f))
    plt.rcParams.update({
        "font.family": "TeX Gyre Pagella", "font.size": 10.5, "axes.titlesize": 11, "axes.labelsize": 10.5,
        "xtick.labelsize": 9.5, "ytick.labelsize": 9.5, "legend.fontsize": 9.5,
        "axes.edgecolor": "black", "axes.linewidth": 0.8, "axes.labelcolor": "black", "text.color": "black",
        "axes.spines.top": True, "axes.spines.right": True,
        "xtick.color": "black", "ytick.color": "black", "xtick.direction": "in", "ytick.direction": "in",
        "xtick.top": True, "ytick.right": True, "xtick.major.size": 3, "ytick.major.size": 3,
        "axes.grid": True, "grid.color": "0.6", "grid.linewidth": 0.5, "grid.linestyle": (0, (2, 2)),
        "axes.axisbelow": True, "legend.frameon": False, "hatch.color": "0.35", "hatch.linewidth": 0.5,
        "lines.linewidth": 1.3, "lines.markersize": 4, "savefig.facecolor": "white",
    })


def decimal(ax, eje="y"):
    """Coma decimal en las marcas del eje."""
    fmt = FuncFormatter(lambda v, _: f"{v:g}".replace(".", ",").replace("-", "−"))
    (ax.yaxis if eje == "y" else ax.xaxis).set_major_formatter(fmt)
