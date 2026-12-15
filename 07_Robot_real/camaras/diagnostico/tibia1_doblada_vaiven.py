#!/usr/bin/env python3
"""Dobla la tibia 1 (100°→30°) y la mueve en vaivén 25-35° tres veces con las demás sostenidas y registra órdenes y
sensores, para separar fallo de motor y de sensor (30-nov-2026).
Uso: grabar_caminata.py --nombre diag --ejecutor diagnostico/mover_una_por_una.py -- """
import argparse, csv, os, sys, time
from pathlib import Path

import numpy as np

sys.path.insert(0, str(Path(__file__).resolve().parents[3] / "06_Aprendizaje_PPO" / "entrenamiento_real_20261016"))
import ejecutar_politica_robot as R  # noqa: E402

PRUEBA = []


def main():
    ap = argparse.ArgumentParser(); ap.add_argument("--salida", type=Path, required=True)
    a, _ = ap.parse_known_args()
    fd = R.abrir("/dev/ttyACM0"); lec = R.Lector(fd)
    time.sleep(2.0); os.read(fd, 4096); os.write(fd, b"@")
    while True:
        l = lec.linea(timeout=8.0)
        if l is None:
            sys.exit("El Uno no respondió STREAM_LISTO")
        if l.startswith("STREAM_LISTO"):
            break
    f = a.salida.open("w", newline=""); w = csv.writer(f)
    w.writerow(["t", "articulacion", *[f"orden_{i}" for i in range(12)], *R.SENSORES])
    t0 = time.time(); a.salida.with_suffix(".inicio.txt").write_text(f"{t0:.6f}\n")

    def enviar(g, nombre):
        os.write(fd, ("S," + ",".join(map(str, g)) + "\n").encode())
        l = lec.linea(timeout=0.3)
        v = l.split(",")[2:] if l and l.startswith("R,") else []
        w.writerow([round(time.time() - t0, 3), nombre, *g, *v]); time.sleep(0.02)

    base = list(R.BASE)
    try:
        for _ in range(40):
            enviar(base, "quieto")
        g = list(base)
        def ir(x, paso, espera, nombre):
            while g[8] != x:
                g[8] = min(g[8] + paso, x) if x > g[8] else max(g[8] - paso, x)
                enviar(g, nombre)
            for _ in range(espera):
                enviar(g, nombre)
        ir(30, 1, 40, "doblar")
        for _ in range(3):
            ti = time.time()
            while time.time() - ti < 4.0:
                g[8] = int(round(30 + 5 * np.sin(np.pi * (time.time() - ti))))
                enviar(g, "vaiven")
        g[8] = 30
        ir(30, 1, 30, "quieta_doblada")
        ir(100, 1, 20, "volver")
    finally:
        os.write(fd, b"X\n"); time.sleep(0.2); os.close(fd); f.close()
        print("Registro:", a.salida)


if __name__ == "__main__":
    main()
