#!/usr/bin/env python3
"""Figuras de resultados en simulación con letra legible (17-nov-2026).

1. gateo_reproducibilidad.png: dos ejecuciones del gateo en Gazebo con la cadencia corregida
   (13 ciclos de 4,32 s), Experimentos/analisis/{linea_base,repeticion}_cadencia_corregida_20260814_*.
2. comparacion_gazebo_mujoco.png: paso en Gazebo y MuJoCo con la misma interfaz (11 ciclos),
   Experimentos/comparacion_simuladores/equivalencia_paso_20260902/comparacion_simuladores.csv.
3. contacto_persistencia_cruda.png: duración de los episodios crudos sin contacto por pata,
   Experimentos/analisis/contactos_debounce_nominal_valido_20260901_0828/episodios_sin_contacto_crudo.csv.
"""
import csv
from pathlib import Path

import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt  # noqa: E402
import numpy as np  # noqa: E402
from matplotlib import font_manager  # noqa: E402

AQUI = Path(__file__).resolve().parent
EXP = AQUI.parent / "Experimentos"
SAL = AQUI / "Figures" / "Resultados"
for f in Path("/usr/share/texmf/fonts/opentype/public/tex-gyre").glob("texgyrepagella-*.otf"):
    font_manager.fontManager.addfont(str(f))
plt.rcParams.update({"font.family": "TeX Gyre Pagella", "font.size": 11, "axes.titlesize": 11.5,
                     "axes.labelsize": 11, "xtick.labelsize": 10, "ytick.labelsize": 10,
                     "legend.fontsize": 10, "axes.spines.top": False, "axes.spines.right": False,
                     "axes.grid": True, "grid.color": "0.85", "grid.linewidth": 0.6})
A, B = "#2a78d6", "#eb6834"


def decimal(ax):
    from matplotlib.ticker import FuncFormatter
    ax.yaxis.set_major_formatter(FuncFormatter(lambda v, _: f"{v:g}".replace(".", ",")))


def leer(p):
    with open(p, encoding="utf-8") as h:
        return list(csv.DictReader(h))


def coma(x, d=1):
    return f"{x:.{d}f}".replace(".", ",")


def reproducibilidad():
    base = EXP / "analisis"
    e1 = leer(base / "linea_base_cadencia_corregida_20260814_1049" / "metricas_por_ciclo.csv")
    e2 = leer(base / "repeticion_cadencia_corregida_20260814_1100" / "metricas_por_ciclo.csv")
    campos = [("avance_m", "(a) Avance por ciclo", "mm", 1000), ("velocidad_media_m_s", "(b) Velocidad media", "mm/s", 1000),
              ("excursion_lateral_m", "(c) Excursión lateral", "mm", 1000), ("pitch_max_abs_deg", "(d) Cabeceo máximo", "grados", 1)]
    fig, axs = plt.subplots(2, 2, figsize=(7.0, 5.0), sharex=True)
    c = np.arange(1, len(e1) + 1)
    for ax, (k, tit, u, esc) in zip(axs.flat, campos):
        ax.plot(c, [float(r[k]) * esc for r in e1], "o-", color=A, ms=4, lw=1.4, label="Ejecución 1")
        ax.plot(c, [float(r[k]) * esc for r in e2], "s--", color=B, ms=4, lw=1.4, label="Ejecución 2")
        ax.set_title(tit, loc="left")
        ax.set_ylabel(u)
        ax.axvspan(0.5, 1.5, color="0.92", zorder=0)
    for ax in axs[1]:
        ax.set_xlabel("Ciclo de marcha")
    for ax in axs.flat:
        ax.set_xticks(range(1, len(e1) + 1, 2))
        decimal(ax)
    h, l = axs[0, 0].get_legend_handles_labels()
    fig.legend(h, l, loc="upper center", ncol=2, frameon=False)
    fig.tight_layout(rect=(0, 0, 1, 0.94))
    fig.savefig(SAL / "gateo_reproducibilidad.png", dpi=250, facecolor="white")
    plt.close(fig)


def gazebo_mujoco():
    filas = {r["simulador"]: r for r in leer(EXP / "comparacion_simuladores/equivalencia_paso_20260902/comparacion_simuladores.csv")}
    met = [("avance_m_ciclo", "(a) Avance por ciclo", "mm", 1000, 1), ("roll_max_deg", "(b) Alabeo máximo", "grados", 1, 2),
           ("pitch_max_deg", "(c) Cabeceo máximo", "grados", 1, 2), ("seguimiento_rms_rad", "(d) Error de seguimiento", "mrad", 1000, 1),
           ("contact_match_percent", "(e) Contactos que coinciden", "%", 1, 1), ("stability_margin_mean_m", "(f) Margen de estabilidad", "mm", 1000, 1)]
    fig, axs = plt.subplots(2, 3, figsize=(7.2, 4.8))
    for ax, (k, tit, u, esc, d) in zip(axs.flat, met):
        v = [float(filas[s][k]) * esc for s in ("Gazebo", "MuJoCo")]
        barras = ax.bar(["Gazebo", "MuJoCo"], v, color=[A, B], width=0.6)
        for b_, x in zip(barras, v):
            ax.text(b_.get_x() + b_.get_width() / 2, x, coma(x, d), ha="center", va="bottom", fontsize=10)
        ax.set_title(tit, loc="left", fontsize=10.5)
        ax.set_ylabel(u)
        ax.set_ylim(0, max(v) * 1.22 if max(v) > 0 else 1)
        ax.grid(axis="x", visible=False)
        decimal(ax)
    fig.tight_layout()
    fig.savefig(SAL / "comparacion_gazebo_mujoco.png", dpi=250, facecolor="white")
    plt.close(fig)


def contactos():
    rows = leer(EXP / "analisis/contactos_debounce_nominal_valido_20260901_0828/episodios_sin_contacto_crudo.csv")
    patas = [("fl", "Delantera\nizquierda"), ("fr", "Delantera\nderecha"), ("rl", "Trasera\nizquierda"), ("rr", "Trasera\nderecha")]
    media, maxi = [], []
    for k, _ in patas:
        d = [float(r["duration_s"]) for r in rows if r["leg"] == k and r["duration_s"]]
        media.append(np.mean(d) if d else 0)
        maxi.append(max(d) if d else 0)
    x = np.arange(4)
    fig, ax = plt.subplots(figsize=(7.0, 3.6))
    ax.bar(x - 0.18, media, 0.36, color=A, label="Duración media")
    ax.bar(x + 0.18, maxi, 0.36, color=B, label="Duración máxima")
    ax.axhline(0.12, color="black", ls="--", lw=1.1, label="Umbral del filtro de pérdida de contacto (0,12 s)")
    ax.set_xticks(x, [n for _, n in patas])
    ax.set_xlabel("Pata")
    ax.set_ylabel("Tiempo sin contacto (s)")
    ax.grid(axis="x", visible=False)
    ax.legend(frameon=False, loc="upper right")
    ax.set_ylim(0, 1.25)
    decimal(ax)
    fig.tight_layout()
    fig.savefig(SAL / "contacto_persistencia_cruda.png", dpi=250, facecolor="white")
    plt.close(fig)


if __name__ == "__main__":
    reproducibilidad()
    gazebo_mujoco()
    contactos()
    print("listo")
