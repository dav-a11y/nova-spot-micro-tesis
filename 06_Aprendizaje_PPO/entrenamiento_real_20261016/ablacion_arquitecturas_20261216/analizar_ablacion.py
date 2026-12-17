#!/usr/bin/env python3
"""Resultados de la ablación de arquitecturas (16-dic-2026): gráficas y tabla por marcha.

Por marcha (trote, galope, carrera):
  graficas/recompensa_<marcha>.png   recompensa de entrenamiento (media móvil de 100 episodios) de las 5 redes,
                                     frente a pasos y frente a horas de reloj, con el punto de convergencia.
  graficas/viabilidad_<marcha>.png   viabilidad (20 episodios, semillas 1001-1020) de cada copia guardada.
y resumen.csv con, por red: parámetros, convergencia (pasos y horas), recompensa final, mejor viabilidad (20 ep.)
y su confirmación con 60 episodios nuevos (semillas 1021-1080); la política de la tesis, como referencia.

Convergencia: el mismo criterio que graficas_convergencia.py (media móvil de 100 episodios, banda de ±2 % del
recorrido alrededor del valor final; si el punto cae en el último 20 % del entrenamiento, NO convergió).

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
# Paleta categórica de la skill dataviz (modo claro), en orden fijo por red.
COLOR = dict(base="#257de0", a1="#f47230", a3="#00b894", a4="#f2a600", a5="#ee7fac")
TINTA, TINTA2, REJILLA = "#1f1f1d", "#5f5e58", "#e4e3df"
TESIS = dict(trote="ppo_v32_trote_semilla_9209_650k (60 %)", galope="ppo_v32_galope_semilla_9407_475k (60 %)",
             carrera="ppo_v32_carrera_semilla_9301_500k (95 %)")


def parametros(red):
    """Parámetros del actor + crítico (22 entradas, 12 salidas, 1 valor; + 12 log-std)."""
    n, total = 22, 0
    for neuronas, _ in ARQUITECTURAS[red]:
        total += 2 * (n * neuronas + neuronas)
        n = neuronas
    return total + n * 12 + 12 + n + 1 + 12


def monitor(m, q):
    ruta = AQUI / f"{m}_{q}/semilla_9900/monitor.monitor.csv"
    with ruta.open() as f:
        next(f)
        filas = list(csv.DictReader(f))
    r = np.array([float(x["r"]) for x in filas])
    pasos = np.cumsum([int(x["l"]) for x in filas])
    horas = np.array([float(x["t"]) for x in filas]) / 3600
    return pasos, horas, r


def paso_copia(ruta, total):
    g = re.search(r"policy_(\d+)_steps", ruta)
    return int(g.group(1)) if g else total


def viabilidad(m, q, total):
    ruta = AQUI / f"viabilidad_{m}_{q}.csv"
    if not ruta.exists():
        return np.array([]), np.array([]), None
    filas = list(csv.DictReader(ruta.open()))
    filas.sort(key=lambda f: paso_copia(f["copia"], total))
    x = np.array([paso_copia(f["copia"], total) for f in filas])
    v = np.array([float(f["viabilidad"]) for f in filas])
    mejor = max(filas, key=lambda f: (float(f["viabilidad"]), paso_copia(f["copia"], total)))
    return x, v, mejor


def confirmacion(m, q):
    ruta = AQUI / f"confirmacion_{m}_{q}.csv"
    return float(next(csv.DictReader(ruta.open()))["viabilidad"]) if ruta.exists() else None


def estilo(ax):
    for lado in ("top", "right"):
        ax.spines[lado].set_visible(False)
    for lado in ("left", "bottom"):
        ax.spines[lado].set_color(TINTA2)
    ax.tick_params(colors=TINTA2, labelsize=9)
    ax.grid(color=REJILLA, linewidth=0.8)
    ax.set_axisbelow(True)


def main():
    (AQUI / "graficas").mkdir(exist_ok=True)
    resumen = []
    for m in MARCHAS:
        total = 5_000_000 if m == "galope" else 3_000_000
        fig, (a1, a2) = plt.subplots(1, 2, figsize=(13, 4.8))
        fv, av = plt.subplots(figsize=(8, 5.2))
        for q in REDES:
            pasos, horas, r = monitor(m, q)
            s = G.media_movil(r)
            i, convergio, final = G.convergencia(pasos, r)
            etiqueta = f"{q}: {describir(q)}"
            for ax, x in ((a1, pasos / 1e6), (a2, horas)):
                ax.plot(x, s, color=COLOR[q], linewidth=2, label=etiqueta)
                if convergio:
                    ax.plot(x[i], s[i], "o", color=COLOR[q], markersize=8, markeredgecolor="white", markeredgewidth=2)
            x, v, mejor = viabilidad(m, q, total)
            if len(x):
                av.plot(x / 1e6, v, color=COLOR[q], linewidth=2, marker="o", markersize=4, label=etiqueta)
            resumen.append(dict(
                marcha=m, red=q, capas=describir(q), parametros=parametros(q),
                convergio="sí" if convergio else "no",
                convergencia_pasos=int(pasos[i]) if convergio else "",
                convergencia_horas=round(float(horas[i]), 2) if convergio else "",
                horas_totales=round(float(horas[-1]), 2), recompensa_final=round(float(final), 1),
                mejor_viabilidad_20ep=float(mejor["viabilidad"]) if mejor else "",
                mejor_copia_pasos=paso_copia(mejor["copia"], total) if mejor else "",
                viabilidad_final_20ep=float(v[-1]) if len(v) else "",
                confirmacion_60ep=confirmacion(m, q) if confirmacion(m, q) is not None else ""))
        for ax, xl in ((a1, "Pasos de entrenamiento (millones)"), (a2, "Horas de reloj (11 entrenamientos a la vez)")):
            estilo(ax)
            ax.set_xlabel(xl, color=TINTA2)
            ax.set_ylabel("Recompensa por episodio (media móvil de 100)", color=TINTA2)
            ax.yaxis.set_major_formatter(matplotlib.ticker.FuncFormatter(lambda v, _: f"{v/1000:.0f} mil".replace("-", "−")))
        manos, nombres = a1.get_legend_handles_labels()
        fig.legend(manos, nombres, fontsize=9, frameon=False, loc="lower center", ncol=5)
        fig.suptitle(f"Ablación de arquitecturas · {m}: recompensa de entrenamiento (● = convergencia)",
                     color=TINTA, fontsize=12, x=0.01, ha="left")
        fig.tight_layout(rect=(0, 0.07, 1, 0.95))
        fig.savefig(AQUI / f"graficas/recompensa_{m}.png", dpi=150)
        plt.close(fig)
        estilo(av)
        conf = confirmacion(m, "tesis")
        if conf is not None:
            av.axhline(conf, color=TINTA2, linewidth=1.2, linestyle="--")
            av.text(0.01, conf + 1.5, f"Política de la tesis: {conf:.0f} % (60 episodios nuevos)", color=TINTA2,
                    fontsize=8.5, transform=av.get_yaxis_transform())
        av.set_ylim(-3, 105)
        av.set_xlabel("Pasos de entrenamiento de la copia (millones)", color=TINTA2)
        av.set_ylabel("Viabilidad en simulación (%), 20 episodios", color=TINTA2)
        fv.legend(*av.get_legend_handles_labels(), fontsize=8, frameon=False, loc="lower center", ncol=3)
        fv.suptitle(f"Ablación de arquitecturas · {m}: viabilidad de cada copia", color=TINTA, fontsize=12,
                    x=0.01, ha="left")
        fv.tight_layout(rect=(0, 0.12, 1, 0.95))
        fv.savefig(AQUI / f"graficas/viabilidad_{m}.png", dpi=150)
        plt.close(fv)
        resumen.append(dict(marcha=m, red="tesis", capas="64 tanh → 64 tanh (continuada, " + TESIS[m] + ")",
                            confirmacion_60ep=conf if conf is not None else ""))
    campos = list(resumen[0])
    with (AQUI / "resumen.csv").open("w", newline="") as f:
        w = csv.DictWriter(f, fieldnames=campos)
        w.writeheader()
        w.writerows(resumen)
    for r in resumen:
        print({k: v for k, v in r.items() if v != ""})


if __name__ == "__main__":
    main()
