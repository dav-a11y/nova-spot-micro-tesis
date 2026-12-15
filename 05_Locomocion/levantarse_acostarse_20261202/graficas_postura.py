#!/usr/bin/env python3
"""Gráficas por época de los entrenamientos de levantarse y acostarse (2-dic-2026).

Lee ppo_<modo>/epocas.csv y guarda en graficas/:
  <modo>_premios_castigos.png   cada premio y castigo (promedio por episodio) en cada época
  <modo>_recompensa_exito.png   recompensa total por episodio y porcentaje de éxito
  <modo>_perdidas.png           pérdidas de la red (política, valor) y entropía
Una época = una actualización de PPO (5 entornos x 1024 pasos = 5120 pasos de simulación).
"""
import csv
from pathlib import Path

import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt  # noqa: E402
import numpy as np  # noqa: E402

HERE = Path(__file__).resolve().parent
PREMIOS = {"altura": "seguir la altura de la trayectoria", "meta": "llegar y quedarse en la altura meta"}
CASTIGOS = {"actitud": "inclinar el cuerpo",
            "deslizamiento": "desplazarse sobre el piso", "golpe": "golpear el cuerpo contra el piso",
            "esfuerzo": "esfuerzo de los servos", "correccion": "tamaño de la corrección",
            "suavidad": "cambios bruscos de la corrección", "caida": "volcarse"}
COLORES = ["#2a6fdb", "#e0533d", "#e8a33d", "#8a5cd1", "#3aa676", "#d65db1", "#6b7a8f", "#b5651d", "#1f9fbf"]


def suavizar(y, n=9):
    y = np.asarray(y, float)
    if len(y) < n:
        return y
    k = np.ones(n) / n
    return np.convolve(np.pad(y, (n // 2, n - 1 - n // 2), mode="edge"), k, mode="valid")


def leer(modo):
    with (HERE / f"ppo_{modo}" / "epocas.csv").open() as f:
        filas = [r for r in csv.DictReader(f) if r["recompensa"] not in ("", "nan")]
    return {k: np.array([float(r[k]) for r in filas]) for k in filas[0]}


def graficar(modo):
    d = leer(modo)
    ep = d["epoca"]
    nombre = modo.capitalize()
    out = HERE / "graficas"
    out.mkdir(exist_ok=True)
    plt.rcParams.update({"font.size": 11, "axes.spines.top": False, "axes.spines.right": False})

    fig, (a1, a2) = plt.subplots(2, 1, figsize=(10, 8), sharex=True)
    for i, (k, txt) in enumerate(PREMIOS.items()):
        a1.plot(ep, d[k], color=COLORES[i], alpha=0.25, lw=1)
        a1.plot(ep, suavizar(d[k]), color=COLORES[i], lw=2.2, label=f"{k}: {txt}")
    a1.set_title(f"{nombre} — premios por época (promedio por episodio)")
    a1.set_ylabel("premio")
    a1.legend(loc="lower right", frameon=False)
    for i, (k, txt) in enumerate(CASTIGOS.items()):
        if np.allclose(d[k], 0):
            continue
        c = COLORES[(i + 1) % len(COLORES)]
        a2.plot(ep, d[k], color=c, alpha=0.2, lw=1)
        a2.plot(ep, suavizar(d[k]), color=c, lw=2.2, label=f"{k}: {txt}")
    a2.set_title(f"{nombre} — castigos por época (promedio por episodio)")
    a2.set_ylabel("castigo")
    a2.set_xlabel("época (actualización de PPO, 5120 pasos)")
    a2.legend(loc="lower right", frameon=False, fontsize=9)
    fig.tight_layout()
    fig.savefig(out / f"{modo}_premios_castigos.png", dpi=150)
    plt.close(fig)

    fig, a1 = plt.subplots(figsize=(10, 5))
    a1.plot(ep, d["recompensa"], color="#2a6fdb", alpha=0.25, lw=1)
    a1.plot(ep, suavizar(d["recompensa"]), color="#2a6fdb", lw=2.2, label="recompensa total por episodio")
    a1.set_xlabel("época (actualización de PPO, 5120 pasos)")
    a1.set_ylabel("recompensa", color="#2a6fdb")
    a2 = a1.twinx()
    a2.plot(ep, 100 * suavizar(d["exito"]), color="#3aa676", lw=2.2, label="éxito (%)")
    a2.set_ylabel("episodios con éxito (%)", color="#3aa676")
    a2.set_ylim(-3, 103)
    a2.spines["top"].set_visible(False)
    a1.set_title(f"{nombre} — recompensa y éxito por época")
    fig.legend(loc="lower right", bbox_to_anchor=(0.88, 0.15), frameon=False)
    fig.tight_layout()
    fig.savefig(out / f"{modo}_recompensa_exito.png", dpi=150)
    plt.close(fig)

    fig, ax = plt.subplots(3, 1, figsize=(10, 8), sharex=True)
    for a, k, t, c in zip(ax, ("perdida_politica", "perdida_valor", "entropia"),
                          ("pérdida de la política", "pérdida del valor", "pérdida de entropía"),
                          ("#e0533d", "#8a5cd1", "#6b7a8f")):
        a.plot(ep, d[k], color=c, alpha=0.3, lw=1)
        a.plot(ep, suavizar(d[k]), color=c, lw=2)
        a.set_ylabel(t)
    ax[1].set_yscale("log")
    ax[0].set_title(f"{nombre} — pérdidas de la red por época")
    ax[-1].set_xlabel("época (actualización de PPO, 5120 pasos)")
    fig.tight_layout()
    fig.savefig(out / f"{modo}_perdidas.png", dpi=150)
    plt.close(fig)
    print(modo, len(ep), "épocas; éxito final (últimas 10):", round(100 * np.mean(d["exito"][-10:]), 1), "%")


if __name__ == "__main__":
    for m in ("levantarse", "acostarse"):
        if (HERE / f"ppo_{m}" / "epocas.csv").exists():
            graficar(m)
