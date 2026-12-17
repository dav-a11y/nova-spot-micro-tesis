#!/usr/bin/env python3
"""Figuras explicativas de la extensión «Ablación de arquitecturas» (17-dic-2026).

Lee los resultados de 06_Aprendizaje_PPO/entrenamiento_real_20261016/ablacion_arquitecturas_20261217/ (no los cambia)
y dibuja en graficas/:
  01_redes.png              las 5 redes, capa por capa
  02_tanh_relu.png          tanh y ReLU: función y derivada
  03_mapa_viabilidad.png    viabilidad por marcha y red (cuadro de colores)
  04_presupuesto.png        gradiente del crítico y paso que le queda al actor, por marcha
  05_semillas.png           cada semilla por separado (lo que esconde la media)
y copia las gráficas originales de la ablación con nombres numerados.
Uso: ../.venv-mujoco/bin/python figuras_extension.py
"""
import shutil
from pathlib import Path

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np
import pandas as pd
from matplotlib.patches import FancyBboxPatch

AQUI = Path(__file__).resolve().parent
DATOS = AQUI.parent / "06_Aprendizaje_PPO/entrenamiento_real_20261016/ablacion_arquitecturas_20261217"
SAL = AQUI / "graficas"
SAL.mkdir(exist_ok=True)
ARQS = ["base", "a1", "a3", "a4", "a5"]
MARCHAS = ["trote", "galope", "carrera"]
COLOR = {"base": "#257de0", "a1": "#f47230", "a3": "#00b894", "a4": "#f2a600", "a5": "#ee7fac"}
CAPAS = {"base": [(64, "tanh"), (64, "tanh")], "a1": [(128, "tanh"), (64, "tanh"), (32, "tanh")],
         "a3": [(64, "relu"), (64, "relu")], "a4": [(128, "relu"), (64, "tanh")],
         "a5": [(128, "relu"), (64, "relu"), (32, "tanh")]}
TINTA, TINTA2, REJILLA = "#1f2330", "#5b6170", "#e3e5ea"
C_TANH, C_RELU = "#3b5bdb", "#e8590c"
plt.rcParams.update({"font.family": "DejaVu Sans", "axes.edgecolor": TINTA2, "axes.labelcolor": TINTA,
                     "xtick.color": TINTA2, "ytick.color": TINTA2, "axes.spines.top": False,
                     "axes.spines.right": False})


def guardar(fig, nombre):
    fig.savefig(SAL / nombre, dpi=150, bbox_inches="tight", facecolor="white")
    plt.close(fig)


# 01 · las 5 redes ─────────────────────────────────────────────────────────────────────────────────────────────────
def redes():
    fig, ax = plt.subplots(figsize=(12, 5.6))
    ax.set_xlim(0, 12); ax.set_ylim(-0.75, 5.4); ax.axis("off")
    for fila, q in enumerate(ARQS):
        y = 4.6 - fila * 1.1
        ax.text(0.05, y, q, fontsize=15, fontweight="bold", color=COLOR[q], va="center")
        x = 1.0
        ax.add_patch(FancyBboxPatch((x, y - .22), .9, .44, boxstyle="round,pad=0.02", fc="#f1f3f5", ec=TINTA2))
        ax.text(x + .45, y, "22\nentradas", ha="center", va="center", fontsize=8, color=TINTA)
        x += 1.2
        for n, act in CAPAS[q]:
            ancho = 0.9 + 1.6 * n / 128
            c = C_TANH if act == "tanh" else C_RELU
            ax.annotate("", (x, y), (x - .3, y), arrowprops=dict(arrowstyle="->", color=TINTA2))
            ax.add_patch(FancyBboxPatch((x, y - .3), ancho, .6, boxstyle="round,pad=0.02", fc=c, ec="white", alpha=.9))
            ax.text(x + ancho / 2, y, f"{n} {act}", ha="center", va="center", fontsize=11, color="white",
                    fontweight="bold")
            x += ancho + .3
        ax.annotate("", (x, y), (x - .3, y), arrowprops=dict(arrowstyle="->", color=TINTA2))
        ax.add_patch(FancyBboxPatch((x, y - .22), 1.25, .44, boxstyle="round,pad=0.02", fc="#f1f3f5", ec=TINTA2))
        ax.text(x + .62, y, "12 correcciones\n(actor) · 1 valor\n(crítico)", ha="center", va="center", fontsize=7,
                color=TINTA)
    ax.text(0.05, -0.6, "Ancho de cada caja ∝ número de neuronas.  ", fontsize=9, color=TINTA2)
    ax.text(3.6, -0.6, "■ tanh", color=C_TANH, fontsize=11, fontweight="bold")
    ax.text(4.5, -0.6, "■ ReLU", color=C_RELU, fontsize=11, fontweight="bold")
    ax.text(5.5, -0.6, "Actor y crítico usan las mismas capas, cada uno con su propia red.", fontsize=9,
            color=TINTA2)
    ax.set_title("Las 5 arquitecturas comparadas", fontsize=15, color=TINTA, loc="left")
    guardar(fig, "01_redes.png")


# 02 · tanh frente a ReLU ──────────────────────────────────────────────────────────────────────────────────────────
def tanh_relu():
    x = np.linspace(-4, 4, 400)
    fig, ejes = plt.subplots(1, 2, figsize=(11, 4.2), constrained_layout=True)
    a = ejes[0]
    a.plot(x, np.tanh(x), color=C_TANH, lw=2.5, label="tanh(x)")
    a.plot(x, np.maximum(0, x), color=C_RELU, lw=2.5, label="ReLU(x) = máx(0, x)")
    a.axhspan(-1, 1, color=C_TANH, alpha=.06)
    a.text(-3.9, 1.12, "tanh nunca sale de −1…1 (tiene techo)", color=C_TANH, fontsize=9)
    a.text(1.0, 3.5, "ReLU crece sin límite", color=C_RELU, fontsize=9)
    a.set_title("La función: lo que la neurona entrega", fontsize=12, color=TINTA, loc="left")
    a.set_ylim(-1.5, 4.2); a.grid(color=REJILLA); a.legend(frameon=False, loc="upper left")
    a = ejes[1]
    a.plot(x, 1 - np.tanh(x) ** 2, color=C_TANH, lw=2.5, label="derivada de tanh")
    a.plot(x, (x > 0).astype(float), color=C_RELU, lw=2.5, label="derivada de ReLU")
    a.axvspan(2.1, 4, color=C_TANH, alpha=.08); a.axvspan(-4, -2.1, color=C_TANH, alpha=.08)
    a.text(2.15, .55, "saturada:\npasa < 6 %\ndel gradiente", color=C_TANH, fontsize=9)
    a.text(-3.95, .12, "ReLU apagada:\npasa 0 %\n(si siempre está\naquí, está «muerta»)", color=C_RELU, fontsize=8)
    a.set_title("La derivada: cuánto gradiente deja pasar", fontsize=12, color=TINTA, loc="left")
    a.set_ylim(-0.05, 1.15); a.grid(color=REJILLA); a.legend(frameon=False, loc="upper left")
    guardar(fig, "02_tanh_relu.png")


# 03 · mapa de viabilidad ──────────────────────────────────────────────────────────────────────────────────────────
def mapa():
    r = pd.read_csv(DATOS / "resumen.csv")
    tesis = {"trote": 51.7, "galope": 33.3, "carrera": 95.0}
    cols = ["tesis"] + ARQS
    M = np.array([[tesis[m]] + [r[(r.marcha == m) & (r.red == q)].viabilidad_60ep_media.item() for q in ARQS]
                  for m in MARCHAS])
    D = np.array([[np.nan] + [r[(r.marcha == m) & (r.red == q)].viabilidad_60ep_desv.item() for q in ARQS]
                  for m in MARCHAS])
    media = np.nanmean(M, axis=0)
    fig, ax = plt.subplots(figsize=(10, 3.6))
    ax.imshow(np.vstack([M, media]), cmap="Greens", vmin=0, vmax=110, aspect="auto")
    for i in range(4):
        for j in range(6):
            v = M[i, j] if i < 3 else media[j]
            txt = f"{v:.1f} %" + (f"\n± {D[i, j]:.0f}" if i < 3 and j > 0 else "")
            mejor = i < 3 and j > 0 and v == M[i, 1:].max()
            ax.text(j, i, ("★ " if mejor else "") + txt, ha="center", va="center", fontsize=11,
                    color="white" if v > 60 else TINTA, fontweight="bold" if mejor or i == 3 else "normal")
    ax.set_xticks(range(6), ["tesis", "base\n64t-64t", "a1\n128t-64t-32t", "a3\n64r-64r", "a4\n128r-64t",
                             "a5\n128r-64r-32t"])
    ax.set_yticks(range(4), ["Trote", "Galope", "Carrera", "Media"])
    ax.axhline(2.5, color="white", lw=4); ax.axvline(.5, color="white", lw=4)
    for s in ax.spines.values():
        s.set_visible(False)
    ax.tick_params(length=0)
    ax.set_title("Viabilidad con 60 episodios nuevos (media ± desviación de 3 semillas); ★ = mejor de la marcha",
                 fontsize=12, color=TINTA, loc="left")
    guardar(fig, "03_mapa_viabilidad.png")


# 04 · presupuesto de gradiente ────────────────────────────────────────────────────────────────────────────────────
def presupuesto():
    d = pd.read_csv(DATOS / "diagnostico_red.csv")
    fig, ejes = plt.subplots(1, 2, figsize=(12, 4.4), constrained_layout=True)
    x = np.arange(3); w = .16
    for k, q in enumerate(ARQS):
        g = [d[(d.marcha == m) & (d.arquitectura == q) & (d.momento == "final")].norma_grad_critico.median()
             for m in MARCHAS]
        f = [d[(d.marcha == m) & (d.arquitectura == q) & (d.momento == "final")].factor_adam.median()
             for m in MARCHAS]
        ejes[0].bar(x + (k - 2) * w, g, w * .9, color=COLOR[q], label=q)
        ejes[1].bar(x + (k - 2) * w, f, w * .9, color=COLOR[q], label=q)
        for i in range(3):
            if q == "a3":
                ejes[0].text(x[i] + (k - 2) * w, g[i] * 1.3, f"{g[i]:,.0f}".replace(",", " "), ha="center",
                             fontsize=8, color=TINTA, rotation=90, va="bottom")
                ejes[1].text(x[i] + (k - 2) * w, f[i] + .02, f"{f[i]:.3f}", ha="center", fontsize=8, color=TINTA,
                             rotation=90, va="bottom")
    ejes[0].set_yscale("log"); ejes[0].set_ylim(50, 2e8)
    ejes[0].set_title("Tamaño del gradiente del crítico (al final)\nmás alto = se lleva más «presupuesto»",
                      fontsize=11, color=TINTA, loc="left")
    ejes[1].set_ylim(0, 1.25)
    ejes[1].set_title("Paso que le queda al actor tras el recorte\n(1 = paso normal, 0 = no aprende)",
                      fontsize=11, color=TINTA, loc="left")
    for a in ejes:
        a.set_xticks(x, ["Trote", "Galope", "Carrera"]); a.grid(axis="y", color=REJILLA)
    ejes[1].legend(frameon=False, ncol=5, loc="upper left")
    guardar(fig, "04_presupuesto_gradiente.png")


# 05 · cada semilla ────────────────────────────────────────────────────────────────────────────────────────────────
def semillas():
    s = pd.read_csv(DATOS / "resumen_semillas.csv")
    fig, ejes = plt.subplots(1, 3, figsize=(12, 4), sharey=True, constrained_layout=True)
    for a, m in zip(ejes, MARCHAS):
        for k, q in enumerate(ARQS):
            v = s[(s.marcha == m) & (s.red == q)].viabilidad_60ep.to_numpy()
            a.plot(k + np.array([-.12, 0, .12])[:len(v)], v, "o", ms=10, color=COLOR[q], mec="white", mew=1.5)
            a.plot([k - .25, k + .25], [v.mean()] * 2, color=TINTA, lw=2)
        a.set_xticks(range(5), ARQS); a.set_title(m.capitalize(), fontsize=12, color=TINTA)
        a.grid(axis="y", color=REJILLA); a.set_ylim(-5, 105)
    ejes[0].set_ylabel("Viabilidad 60 episodios (%)")
    fig.suptitle("Cada punto es una semilla; la raya es la media. Mucha distancia entre puntos = red poco fiable",
                 fontsize=11, color=TINTA, x=.01, ha="left")
    guardar(fig, "05_semillas.png")


def copiar():
    for i, (orig, nuevo) in enumerate([("resumen_viabilidad.png", "06_resumen_viabilidad.png"),
                                       ("recompensa_trote.png", "07_recompensa_trote.png"),
                                       ("recompensa_galope.png", "08_recompensa_galope.png"),
                                       ("recompensa_carrera.png", "09_recompensa_carrera.png"),
                                       ("dinamica_trote.png", "10_dinamica_trote.png"),
                                       ("dinamica_galope.png", "11_dinamica_galope.png"),
                                       ("dinamica_carrera.png", "12_dinamica_carrera.png"),
                                       ("viabilidad_trote.png", "13_viabilidad_copias_trote.png"),
                                       ("viabilidad_galope.png", "14_viabilidad_copias_galope.png"),
                                       ("viabilidad_carrera.png", "15_viabilidad_copias_carrera.png")]):
        shutil.copy(DATOS / "graficas" / orig, SAL / nuevo)


if __name__ == "__main__":
    redes(); tanh_relu(); mapa(); presupuesto(); semillas(); copiar()
    print("\n".join(sorted(p.name for p in SAL.glob("*.png"))))
