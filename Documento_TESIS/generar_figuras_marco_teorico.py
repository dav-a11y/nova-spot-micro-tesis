#!/usr/bin/env python3
"""Figuras del marco teórico sobre las marchas cuadrúpedas (17-nov-2026).

1. secuencias_perro_muybridge.png: paso, trote y galope de un perro real, recortados de las
   láminas 704, 705 y 707 de E. Muybridge, Animal Locomotion (1887), dominio público
   (ver Figures/MarcoTeorico/FUENTES.md).
2. diagrama_apoyos_marchas.png: diagrama de apoyos (qué pata toca el suelo en cada instante del
   ciclo) de las seis marchas de esta tesis.
3. desfases_marchas.png: vista superior con el desfase de cada pata y el factor de apoyo.
4. estabilidad_estatica_dinamica.png: polígono de apoyo con tres patas (marcha estática) frente
   a la línea de apoyo de dos patas diagonales (marcha dinámica).

Los desfases y las fracciones de apoyo son los del generador de marchas del entrenamiento
(Experimentos/entrenamiento_real_20261016/entrenar_ppo_real.py).
"""
from pathlib import Path

import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt  # noqa: E402
import numpy as np  # noqa: E402
from matplotlib.patches import Circle, Ellipse, FancyArrowPatch, Polygon  # noqa: E402
from PIL import Image  # noqa: E402

AQUI = Path(__file__).resolve().parent
DIR = AQUI / "Figures" / "MarcoTeorico"

# Paleta categórica validada (ranuras 1 y 2): patas izquierdas azul, derechas naranja.
IZQ, DER = "#2a78d6", "#eb6834"
TINTA, TINTA2, REJILLA = "#1f1f1e", "#5e5d59", "#d9d8d2"
plt.rcParams.update({"font.family": "DejaVu Sans", "font.size": 9, "text.color": TINTA,
                     "axes.edgecolor": TINTA2, "axes.labelcolor": TINTA, "xtick.color": TINTA2,
                     "ytick.color": TINTA2})

PATAS = ("FL", "FR", "RL", "RR")
NOMBRE = {"FL": "Delantera izq.", "FR": "Delantera der.", "RL": "Trasera izq.", "RR": "Trasera der."}
COLOR = {"FL": IZQ, "RL": IZQ, "FR": DER, "RR": DER}


def apoyo_gateo(c, pata):
    """Gateo (marcha_b): cada pata vuela 0,5 s de su tramo de 0,65 s, en el orden FL, RR, FR, RL."""
    tramo, vuelo = 0.65, 0.5
    inicio = {"FL": 0, "RR": 1, "FR": 2, "RL": 3}[pata] * tramo / (4 * tramo)
    return not (inicio <= c < inicio + vuelo / (4 * tramo))


def apoyo_ciclico(desfases, beta):
    return lambda c, pata: ((c + desfases[pata]) % 1.0) < beta


def apoyo_medio_ciclo(pares):
    """Trote y pace: la pata vuela cuando (ciclo + desfase) < 0,5."""
    return lambda c, pata: ((c + pares[pata]) % 1.0) >= 0.5


MARCHAS = [
    ("Gateo", apoyo_gateo, 1 - 0.5 / 2.6, {"FL": 0, "RR": .25, "FR": .5, "RL": .75}),
    ("Paso", apoyo_ciclico({"FL": .75, "RR": .5, "FR": .25, "RL": 0}, .75), .75,
     {"FL": 0, "RR": .25, "FR": .5, "RL": .75}),
    ("Trote", apoyo_medio_ciclo({"FL": 0, "RR": 0, "FR": .5, "RL": .5}), .5,
     {"FL": 0, "RR": 0, "FR": .5, "RL": .5}),
    ("Carrera", apoyo_ciclico({"FL": 0, "RR": 0, "FR": .5, "RL": .5}, .45), .45,
     {"FL": 0, "RR": 0, "FR": .5, "RL": .5}),
    ("Galope transverso", apoyo_ciclico({"RL": 0, "RR": .1, "FR": .5, "FL": .6}, .40), .40,
     {"RL": 0, "RR": .1, "FR": .5, "FL": .6}),
    ("Pace (ambladura)", apoyo_medio_ciclo({"FL": 0, "RL": 0, "FR": .5, "RR": .5}), .5,
     {"FL": 0, "RL": 0, "FR": .5, "RR": .5}),
]


def secuencias_muybridge():
    def recorte(nombre, filas):
        im = Image.open(DIR / nombre).convert("L")
        a = np.asarray(im, float)
        h, w = a.shape
        sub = a[int(.1 * h):int(.85 * h), int(.08 * w):int(.92 * w)] < 110
        r = np.where(sub.mean(1) > .25)[0]
        c = np.where(sub.mean(0) > .25)[0]
        x0, x1 = c.min() + int(.08 * w), c.max() + int(.08 * w)
        y0, y1 = r.min() + int(.1 * h), r.max() + int(.1 * h)
        return im.crop((x0, y0, x1, y0 + int((y1 - y0) * filas)))

    paneles = [("a) Gateo y paso: la misma secuencia de patas, con distinto tiempo de apoyo (lámina 704)",
                recorte("muybridge_perro_caminando_704.jpg", .25)),
               ("b) Trote (lámina 705)", recorte("muybridge_perro_trotando_705.jpg", .25)),
               ("c) Galope (lámina 707)",
                recorte("muybridge_perro_galopando_707.jpg", .61))]
    alturas = [p.height / p.width for _, p in paneles]
    fig, axs = plt.subplots(3, 1, figsize=(7.2, 7.2 * sum(alturas) + 0.9),
                            gridspec_kw={"height_ratios": alturas})
    for ax, (titulo, im) in zip(axs, paneles):
        ax.imshow(im, cmap="gray")
        ax.set_axis_off()
        ax.set_title(titulo, loc="left", fontsize=9.5, pad=4)
    fig.tight_layout(h_pad=0.6)
    fig.savefig(DIR / "secuencias_perro_muybridge.png", dpi=220, facecolor="white")
    plt.close(fig)


def diagrama_apoyos():
    """Diagrama de apoyos en el estilo de Hildebrand: barra negra = pata en el suelo."""
    from matplotlib import font_manager
    for f in Path("/usr/share/texmf/fonts/opentype/public/tex-gyre").glob("texgyrepagella-*.otf"):
        font_manager.fontManager.addfont(str(f))
    estilo = {"hatch.color": "0.45", "hatch.linewidth": 0.5, "font.family": "TeX Gyre Pagella", "font.size": 9, "axes.edgecolor": "black",
              "axes.linewidth": 0.8, "xtick.color": "black", "ytick.color": "black",
              "xtick.direction": "in", "ytick.direction": "in", "xtick.major.size": 3,
              "ytick.major.size": 0, "text.color": "black", "axes.labelcolor": "black"}
    abrev = {"FL": "DI", "FR": "DD", "RL": "TI", "RR": "TD"}
    with plt.rc_context(estilo):
        fig, axs = plt.subplots(3, 2, figsize=(7.0, 6.2), sharex=True)
        c = np.linspace(0, 1, 2001)[:-1]
        for k, (ax, (nombre, apoyo, beta, _)) in enumerate(zip(axs.T.flat, MARCHAS)):
            for fila, pata in enumerate(PATAS):
                y = 3 - fila
                en_suelo = np.array([apoyo(x, pata) for x in c])
                # fase de vuelo: barra completa gris claro rayada; encima, la fase de apoyo en negro
                ax.barh(y, 1.0, left=0.0, height=0.5, facecolor="0.88", edgecolor="black",
                        linewidth=0.6, hatch="////", zorder=1)
                bordes = np.flatnonzero(np.diff(np.r_[0, en_suelo.astype(int), 0]))
                for ini, fin in zip(bordes[::2], bordes[1::2]):
                    ax.barh(y, (fin - ini) / len(c), left=ini / len(c), height=0.5,
                            color="0.15", edgecolor="black", linewidth=0.6, zorder=2)
            ax.set_yticks(range(4), [abrev[p] for p in reversed(PATAS)])
            ax.set_xlim(0, 1)
            ax.set_ylim(-0.6, 3.6)
            ax.set_xticks([0, .25, .5, .75, 1], ["0", "0,25", "0,50", "0,75", "1"])
            for x in (.25, .5, .75):
                ax.axvline(x, color="0.6", linewidth=0.5, linestyle=(0, (2, 2)), zorder=0)
            ax.set_title(f"({'abcdef'[k]}) {nombre}", loc="left", fontsize=10)
            ax.set_title(f"β = {beta:.2f}".replace(".", ","), loc="right", fontsize=9.5)
        for ax in axs[-1]:
            ax.set_xlabel("Fracción del ciclo de marcha")
        for ax in axs[:, 0]:
            ax.set_ylabel("Pata")
        h = [plt.Rectangle((0, 0), 1, 1, facecolor="0.15", edgecolor="black", linewidth=0.6),
             plt.Rectangle((0, 0), 1, 1, facecolor="0.88", edgecolor="black", linewidth=0.6, hatch="////")]
        fig.legend(h, ["Fase de apoyo (pata en el suelo)", "Fase de vuelo (pata en el aire)"],
                   loc="upper center", ncol=2, frameon=False, bbox_to_anchor=(0.5, 1.0), fontsize=9)
        fig.text(0.5, 0.005, "DI: delantera izquierda · DD: delantera derecha · TI: trasera izquierda · "
                 "TD: trasera derecha · β: factor de apoyo", ha="center", va="bottom", fontsize=8.5)
        fig.tight_layout(rect=(0, 0.03, 1, 0.96), h_pad=1.2, w_pad=1.5)
        fig.savefig(DIR / "diagrama_apoyos_marchas.png", dpi=300, facecolor="white")
        plt.close(fig)


def instantes_de_vuelo(apoyo):
    """Fracción del ciclo en que se levanta cada pata, con la primera en 0."""
    c = np.linspace(0, 1, 4001)[:-1]
    lev = {}
    for p in PATAS:
        st = np.array([apoyo(x, p) for x in c])
        lev[p] = c[next(i for i in range(len(c)) if st[i - 1] and not st[i])]
    m = min(lev.values())
    return {p: round((v - m) % 1.0, 2) for p, v in lev.items()}


def desfases():
    fig, axs = plt.subplots(1, 6, figsize=(7.4, 2.9))
    pos = {"FL": (-0.62, 0.95), "FR": (0.62, 0.95), "RL": (-0.62, -0.95), "RR": (0.62, -0.95)}
    for ax, (nombre, apoyo, beta, _) in zip(axs, MARCHAS):
        fases = instantes_de_vuelo(apoyo)
        ax.add_patch(Ellipse((0, 0), 0.75, 2.5, color="#c9c8c1"))
        ax.add_patch(Circle((0, 1.42), 0.22, color="#a3a29a"))      # cabeza: indica hacia dónde avanza
        for pata, (x, y) in pos.items():
            ax.plot([np.sign(x) * 0.3, x - np.sign(x) * 0.29], [y, y], color=TINTA2, linewidth=1.2)
            ax.add_patch(Circle((x, y), 0.29, facecolor="white", edgecolor=COLOR[pata], linewidth=2, zorder=3))
            ax.text(x, y, f"{fases[pata]:g}".replace(".", ","), ha="center", va="center", fontsize=7.5, zorder=4)
        ax.set_xlim(-1.05, 1.05)
        ax.set_ylim(-1.5, 1.8)
        ax.set_aspect("equal")
        ax.set_axis_off()
        titulo = nombre.replace(" transverso", "\ntransverso").replace(" (ambladura)", "\n(ambladura)")
        ax.text(0, -1.75, titulo, ha="center", va="top", fontsize=8.5)
        ax.text(0, -2.5, f"β = {beta:.2f}".replace(".", ","),
                ha="center", va="top", fontsize=8, color=TINTA2)
    fig.subplots_adjust(left=0.01, right=0.99, top=0.98, bottom=0.25, wspace=0.05)
    fig.savefig(DIR / "desfases_marchas.png", dpi=220, facecolor="white")
    plt.close(fig)


def estabilidad():
    fig, axs = plt.subplots(1, 2, figsize=(7.0, 3.3))
    pies = {"FL": (-0.55, 1.0), "FR": (0.55, 1.0), "RL": (-0.55, -1.0), "RR": (0.55, -1.0)}
    casos = [("a) Gateo: tres patas apoyadas (estática)", ("FL", "FR", "RL"), "RR"),
             ("b) Trote: dos patas diagonales (dinámica)", ("FL", "RR"), None)]
    for ax, (titulo, apoyadas, _) in zip(axs, casos):
        ax.add_patch(Ellipse((0, 0), 0.8, 2.4, color="#e4e3dd", zorder=0))
        if len(apoyadas) == 3:
            ax.add_patch(Polygon([pies[p] for p in apoyadas], closed=True, facecolor="#cde2fb",
                                 edgecolor=IZQ, linewidth=1.5, zorder=1))
            cog = (-0.12, 0.25)
            # margen: distancia a la arista más cercana (FR-RL)
            p1, p2 = np.array(pies["FR"]), np.array(pies["RL"])
            d = p2 - p1
            t = np.dot(np.array(cog) - p1, d) / np.dot(d, d)
            pie_m = p1 + t * d
            ax.add_patch(FancyArrowPatch(cog, pie_m, arrowstyle="<->", mutation_scale=9, color=TINTA, zorder=3))
            ax.text((cog[0] + pie_m[0]) / 2 + 0.06, (cog[1] + pie_m[1]) / 2 + 0.06, "margen", fontsize=8, ha="left")
        else:
            ax.plot(*zip(pies["FL"], pies["RR"]), color=IZQ, linewidth=2.2, zorder=1)
            cog = (0.0, 0.0)
            ax.text(0.12, 0.22, "línea de apoyo", fontsize=8, rotation=-61, ha="left")
        for p, (x, y) in pies.items():
            apoyada = p in apoyadas
            ax.add_patch(Circle((x, y), 0.13, facecolor=COLOR[p] if apoyada else "white",
                                edgecolor=COLOR[p], linewidth=1.6, zorder=2))
            ax.text(x + (0.2 if x > 0 else -0.2), y, "apoyada" if apoyada else "en el aire",
                    fontsize=7.5, ha="left" if x > 0 else "right", va="center", color=TINTA2)
        ax.plot(*cog, marker="o", markersize=8, color=TINTA, zorder=4)
        ax.text(cog[0] - 0.08, cog[1] + 0.12, "CM", fontsize=8, ha="right")
        ax.set_xlim(-1.6, 1.6)
        ax.set_ylim(-1.35, 1.45)
        ax.set_aspect("equal")
        ax.set_axis_off()
        ax.set_title(titulo, fontsize=9, loc="left")
    fig.tight_layout()
    fig.savefig(DIR / "estabilidad_estatica_dinamica.png", dpi=220, facecolor="white")
    plt.close(fig)


def objetivo_recortado(eps=0.2):
    """Objetivo recortado de PPO para una ventaja positiva y una negativa (Schulman et al., 2017)."""
    rho = np.linspace(0.4, 1.6, 601)
    fig, axs = plt.subplots(1, 2, figsize=(7.0, 2.9), sharey=False)
    casos = [("a) Acción mejor de lo esperado ($\\hat{A}>0$)", 1.0), ("b) Acción peor de lo esperado ($\\hat{A}<0$)", -1.0)]
    for ax, (titulo, A) in zip(axs, casos):
        L = np.minimum(rho * A, np.clip(rho, 1 - eps, 1 + eps) * A)
        if A > 0:
            ax.axvspan(1 + eps, rho[-1], color="#e4e3dd", zorder=0)
            ax.text((1 + eps + rho[-1]) / 2, 0.22, "zona\nrecortada:\nno se premia\nsubir más", fontsize=7, color=TINTA2,
                    ha="center", va="center", transform=ax.get_xaxis_transform())
        else:
            ax.axvspan(rho[0], 1 - eps, color="#e4e3dd", zorder=0)
            ax.text((rho[0] + 1 - eps) / 2, 0.22, "zona\nrecortada:\nno se premia\nbajar más", fontsize=7, color=TINTA2,
                    ha="center", va="center", transform=ax.get_xaxis_transform())
        ax.plot(rho, L, color=IZQ, linewidth=2)
        ax.axvline(1.0, color=TINTA2, linewidth=0.8, linestyle="--")
        # Etiqueta en la zona libre bajo la curva, sin tocar la línea azul ni la zona recortada.
        if A > 0:
            ax.text(1.02, 0.40, "política\nsin cambio", fontsize=7.5, color=TINTA2, ha="left", va="center",
                    transform=ax.get_xaxis_transform())
        else:
            ax.text(0.965, 0.40, "política\nsin cambio", fontsize=7.5, color=TINTA2, ha="right", va="center",
                    transform=ax.get_xaxis_transform())
        ax.margins(y=0.12)
        for x in (1 - eps, 1 + eps):
            ax.axvline(x, color=REJILLA, linewidth=0.8)
        ax.set_xticks([0.6, 0.8, 1.0, 1.2, 1.4], ["0,6", "0,8 (1−ε)", "1", "1,2 (1+ε)", "1,4"], fontsize=7.5)
        ax.set_xlabel("ρ = probabilidad nueva / probabilidad anterior", fontsize=8)
        ax.set_ylabel("Objetivo $L^{\\mathrm{CLIP}}$ (en unidades de $|\\hat{A}|$)", fontsize=8)
        marcas = [-1.6, -1.4, -1.2, -1.0, -0.8] if A < 0 else [0.4, 0.6, 0.8, 1.0, 1.2]
        ax.set_yticks(marcas, [f"{v:.1f}".replace(".", ",").replace("-", "−") for v in marcas], fontsize=7.5)
        ax.grid(axis="y", color=REJILLA, linewidth=0.5)
        for s in ("top", "right"):
            ax.spines[s].set_visible(False)
        ax.set_title(titulo, loc="left", fontsize=9)
    fig.tight_layout()
    fig.savefig(DIR / "ppo_objetivo_recortado.png", dpi=220, facecolor="white")
    plt.close(fig)


if __name__ == "__main__":
    secuencias_muybridge()
    diagrama_apoyos()
    desfases()
    estabilidad()
    objetivo_recortado()
    print("Figuras del marco teórico generadas en", DIR)
