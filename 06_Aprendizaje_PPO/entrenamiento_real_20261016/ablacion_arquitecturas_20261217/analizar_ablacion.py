#!/usr/bin/env python3
"""Resultados de la ablación de arquitecturas (17-dic-2026): 5 redes × 3 marchas × 3 semillas.

Escribe en graficas/:
  recompensa_<marcha>.png   recompensa de entrenamiento (media móvil de 100 episodios) de cada red: línea = media de
                            las 3 semillas, banda = mínimo y máximo; frente a pasos y frente a horas de reloj.
                            En la carrera es la etapa 1 (la que aprende desde cero).
  viabilidad_<marcha>.png   viabilidad (20 episodios, semillas 1001-1020) de cada copia guardada: media y banda.
  resumen_viabilidad.png    viabilidad confirmada con 60 episodios nuevos (1021-1080): barra = media de las 3
                            semillas, puntos = cada semilla, línea = política de la tesis.
y las tablas resumen_semillas.csv (una fila por entrenamiento) y resumen.csv (media por red), más la tabla en Markdown.

Convergencia: el criterio de graficas_convergencia.py (media móvil de 100 episodios, banda de ±2 % del recorrido
alrededor del valor final; si el punto cae en el último 20 % del entrenamiento, no convergió).

Uso: ../../../.venv-mujoco/bin/python analizar_ablacion.py
"""
import csv
import re
import sys
from pathlib import Path

import matplotlib
import numpy as np

matplotlib.use("Agg")
import matplotlib.pyplot as plt  # noqa: E402
import matplotlib.ticker  # noqa: E402

AQUI = Path(__file__).resolve().parent
sys.path.insert(0, str(AQUI.parent))
import graficas_convergencia as G  # noqa: E402
from arquitecturas import ARQUITECTURAS, describir  # noqa: E402

MARCHAS = ["trote", "galope", "carrera"]
REDES = ["base", "a1", "a3", "a4", "a5"]
SEMILLAS = [9900, 9901, 9902]
PASOS = dict(trote=3_000_000, galope=5_000_000, carrera=500_000)
# Paleta categórica de la skill dataviz (modo claro), en orden fijo por red.
COLOR = dict(base="#257de0", a1="#f47230", a3="#00b894", a4="#f2a600", a5="#ee7fac")
TINTA, TINTA2, REJILLA = "#1f1f1d", "#5f5e58", "#e4e3df"


def parametros(red):
    """Parámetros del actor + crítico (22 entradas, 12 salidas, 1 valor, 12 log-std)."""
    n, total = 22, 0
    for neuronas, _ in ARQUITECTURAS[red]:
        total += 2 * (n * neuronas + neuronas)
        n = neuronas
    return total + n * 12 + 12 + n + 1 + 12


def monitor(carpeta):
    with (carpeta / "monitor.monitor.csv").open() as f:
        next(f)
        filas = list(csv.DictReader(f))
    r = np.array([float(x["r"]) for x in filas])
    pasos = np.cumsum([int(x["l"]) for x in filas])
    horas = np.array([float(x["t"]) for x in filas]) / 3600
    return pasos, horas, r


def paso_copia(ruta, total):
    g = re.search(r"policy_(\d+)_steps", ruta)
    return int(g.group(1)) if g else total


def viabilidad(n, total):
    ruta = AQUI / f"viabilidad_{n}.csv"
    if not ruta.exists():
        return {}, None
    filas = list(csv.DictReader(ruta.open()))
    v = {paso_copia(f["copia"], total): float(f["viabilidad"]) for f in filas}
    mejor = max(filas, key=lambda f: (float(f["viabilidad"]), paso_copia(f["copia"], total)))
    return v, mejor


def confirmacion(n):
    ruta = AQUI / f"confirmacion_{n}.csv"
    return float(next(csv.DictReader(ruta.open()))["viabilidad"]) if ruta.exists() else None


def estilo(ax):
    for lado in ("top", "right"):
        ax.spines[lado].set_visible(False)
    for lado in ("left", "bottom"):
        ax.spines[lado].set_color(TINTA2)
    ax.tick_params(colors=TINTA2, labelsize=9)
    ax.grid(color=REJILLA, linewidth=0.8)
    ax.set_axisbelow(True)


def miles(ax):
    ax.yaxis.set_major_formatter(matplotlib.ticker.FuncFormatter(lambda v, _: f"{v/1000:.0f} mil".replace("-", "−")))


def main():
    (AQUI / "graficas").mkdir(exist_ok=True)
    filas, medias, conf_media = [], [], {}
    for m in MARCHAS:
        total = PASOS[m]
        fig, (a1, a2) = plt.subplots(1, 2, figsize=(13, 5))
        fv, av = plt.subplots(figsize=(8, 5.2))
        for q in REDES:
            curvas, curvas_h, viab = [], [], []
            for s in SEMILLAS:
                n = f"{m}_{q}_{s}"
                aprende = AQUI / (f"carrera_etapa1_{q}" if m == "carrera" else f"{m}_{q}") / f"semilla_{s}"
                if not (aprende / "monitor.monitor.csv").exists():
                    continue
                pasos, horas, r = monitor(aprende)
                i, convergio, final = G.convergencia(pasos, r)
                suave = G.media_movil(r)
                curvas.append((pasos, suave))
                curvas_h.append((horas, suave))
                v, mejor = viabilidad(n, total)
                viab.append(v)
                filas.append(dict(
                    marcha=m, red=q, semilla=s, convergio="sí" if convergio else "no",
                    convergencia_pasos=int(pasos[i]) if convergio else "",
                    convergencia_horas=round(float(horas[i]), 2) if convergio else "",
                    horas_totales=round(float(horas[-1]), 2), recompensa_final=round(float(final), 1),
                    mejor_copia=paso_copia(mejor["copia"], total) if mejor else "",
                    mejor_viabilidad_20ep=float(mejor["viabilidad"]) if mejor else "",
                    viabilidad_60ep=confirmacion(n) if confirmacion(n) is not None else ""))
            if not curvas:
                continue
            # Media y banda (mín.–máx.) de las semillas sobre una rejilla común de pasos / horas.
            for ax, cs in ((a1, curvas), (a2, curvas_h)):
                fin = min(c[0][-1] for c in cs)
                x = np.linspace(0, fin, 400)
                ys = np.array([np.interp(x, c[0], c[1]) for c in cs])
                esc = 1e6 if ax is a1 else 1.0
                ax.fill_between(x / esc, ys.min(0), ys.max(0), color=COLOR[q], alpha=0.15, linewidth=0)
                ax.plot(x / esc, ys.mean(0), color=COLOR[q], linewidth=2, label=f"{q}: {describir(q)}")
            pasos_v = sorted(set().union(*[v.keys() for v in viab]))
            if pasos_v:
                vs = np.array([[v.get(p, np.nan) for p in pasos_v] for v in viab])
                xv = np.array(pasos_v) / 1e6
                av.fill_between(xv, np.nanmin(vs, 0), np.nanmax(vs, 0), color=COLOR[q], alpha=0.15, linewidth=0)
                av.plot(xv, np.nanmean(vs, 0), color=COLOR[q], linewidth=2, marker="o", markersize=3.5,
                        label=f"{q}: {describir(q)}")
            sub = [f for f in filas if f["marcha"] == m and f["red"] == q]
            c60 = [f["viabilidad_60ep"] for f in sub if f["viabilidad_60ep"] != ""]
            conv = [f["convergencia_pasos"] for f in sub if f["convergencia_pasos"] != ""]
            convh = [f["convergencia_horas"] for f in sub if f["convergencia_horas"] != ""]
            conf_media[(m, q)] = c60
            medias.append(dict(
                marcha=m, red=q, capas=describir(q), parametros=parametros(q), semillas=len(sub),
                viabilidad_60ep_media=round(float(np.mean(c60)), 1) if c60 else "",
                viabilidad_60ep_desv=round(float(np.std(c60)), 1) if c60 else "",
                viabilidad_60ep_min=min(c60) if c60 else "", viabilidad_60ep_max=max(c60) if c60 else "",
                convergieron=f"{len(conv)}/{len(sub)}",
                convergencia_pasos_media=int(np.mean(conv)) if conv else "",
                convergencia_horas_media=round(float(np.mean(convh)), 2) if convh else "",
                recompensa_final_media=round(float(np.mean([f["recompensa_final"] for f in sub])), 1),
                horas_totales_media=round(float(np.mean([f["horas_totales"] for f in sub])), 2)))
        etapa = " (etapa 1: aprende desde cero con el modelo suave)" if m == "carrera" else ""
        for ax, xl in ((a1, "Pasos de entrenamiento (millones)"), (a2, "Horas de reloj (12 entrenamientos a la vez)")):
            estilo(ax)
            miles(ax)
            ax.set_xlabel(xl, color=TINTA2)
            ax.set_ylabel("Recompensa por episodio (media móvil de 100)", color=TINTA2)
        fig.legend(*a1.get_legend_handles_labels(), fontsize=9, frameon=False, loc="lower center", ncol=5)
        fig.suptitle(f"Ablación · {m}: recompensa de entrenamiento{etapa}. Línea = media de 3 semillas; banda = mín.–máx.",
                     color=TINTA, fontsize=11.5, x=0.01, ha="left")
        fig.tight_layout(rect=(0, 0.07, 1, 0.95))
        fig.savefig(AQUI / f"graficas/recompensa_{m}.png", dpi=150)
        plt.close(fig)
        estilo(av)
        tesis = confirmacion(f"{m}_tesis")
        if tesis is not None:
            av.axhline(tesis, color=TINTA2, linewidth=1.2, linestyle="--")
            av.text(0.01, tesis + 1.5, f"Política de la tesis: {tesis:.0f} % (60 episodios nuevos)", color=TINTA2,
                    fontsize=8.5, transform=av.get_yaxis_transform())
        av.set_ylim(-3, 105)
        av.set_xlabel("Pasos de entrenamiento de la copia (millones)" + (", etapa 2" if m == "carrera" else ""),
                      color=TINTA2)
        av.set_ylabel("Viabilidad en simulación (%), 20 episodios", color=TINTA2)
        fv.legend(*av.get_legend_handles_labels(), fontsize=8, frameon=False, loc="lower center", ncol=3)
        fv.suptitle(f"Ablación · {m}: viabilidad de cada copia (media de 3 semillas; banda = mín.–máx.)", color=TINTA,
                    fontsize=11.5, x=0.01, ha="left")
        fv.tight_layout(rect=(0, 0.12, 1, 0.95))
        fv.savefig(AQUI / f"graficas/viabilidad_{m}.png", dpi=150)
        plt.close(fv)

    # Resumen: viabilidad confirmada con 60 episodios nuevos, por marcha y red.
    fr, ejes = plt.subplots(1, 3, figsize=(14, 4.8), sharey=True)
    for ax, m in zip(ejes, MARCHAS):
        estilo(ax)
        for k, q in enumerate(REDES):
            vals = conf_media.get((m, q), [])
            if not vals:
                continue
            ax.bar(k, np.mean(vals), width=0.7, color=COLOR[q], edgecolor="white", linewidth=2)
            ax.plot([k] * len(vals), vals, "o", color=TINTA, markersize=5, markeredgecolor="white", markeredgewidth=1)
            ax.text(k, np.mean(vals) + 3, f"{np.mean(vals):.0f} %", ha="center", color=TINTA, fontsize=9)
        tesis = confirmacion(f"{m}_tesis")
        if tesis is not None:
            ax.axhline(tesis, color=TINTA2, linewidth=1.2, linestyle="--")
            ax.text(4.45, tesis + 1.5, f"tesis {tesis:.0f} %", color=TINTA2, fontsize=8.5, ha="right")
        ax.set_xticks(range(len(REDES)), REDES)
        ax.set_title(m.capitalize(), color=TINTA, fontsize=11)
        ax.set_ylim(0, 110)
    ejes[0].set_ylabel("Viabilidad con 60 episodios nuevos (%)", color=TINTA2)
    fr.suptitle("Ablación de arquitecturas: barra = media de 3 semillas; puntos = cada semilla; línea = política de la tesis",
                color=TINTA, fontsize=11.5, x=0.01, ha="left")
    pie = " · ".join(f"{q}: {describir(q)}" for q in REDES)
    fr.text(0.01, 0.015, pie, color=TINTA2, fontsize=8.5)
    fr.tight_layout(rect=(0, 0.05, 1, 0.94))
    fr.savefig(AQUI / "graficas/resumen_viabilidad.png", dpi=150)
    plt.close(fr)

    for nombre, datos in (("resumen_semillas.csv", filas), ("resumen.csv", medias)):
        with (AQUI / nombre).open("w", newline="") as f:
            w = csv.DictWriter(f, fieldnames=list(datos[0]))
            w.writeheader()
            w.writerows(datos)
    print("| Marcha | Red | Viabilidad 60 ep. (media ± desv.) | Mín.–máx. | Convergieron | Convergencia (pasos) | Horas |")
    print("|---|---|---|---|---|---|---|")
    for m in MARCHAS:
        t = confirmacion(f"{m}_tesis")
        print(f"| {m} | tesis | {t} % | | | | |")
        for r in (x for x in medias if x["marcha"] == m):
            print(f"| {m} | {r['red']} | {r['viabilidad_60ep_media']} ± {r['viabilidad_60ep_desv']} % | "
                  f"{r['viabilidad_60ep_min']}–{r['viabilidad_60ep_max']} % | {r['convergieron']} | "
                  f"{r['convergencia_pasos_media']} | {r['convergencia_horas_media']} |")


if __name__ == "__main__":
    main()
