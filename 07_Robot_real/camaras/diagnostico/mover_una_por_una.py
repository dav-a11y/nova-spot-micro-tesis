#!/usr/bin/env python3
"""Mueve una articulación a la vez (±10°, 2 ciclos de 2 s) con las demás sostenidas y registra órdenes y
sensores, para separar fallo de motor y de sensor (30-nov-2026).
Uso: grabar_caminata.py --nombre diag --ejecutor diagnostico/mover_una_por_una.py -- """
import argparse, csv, os, sys, time
from pathlib import Path

import numpy as np

sys.path.insert(0, str(Path(__file__).resolve().parents[3] / "06_Aprendizaje_PPO" / "entrenamiento_real_20261016"))
import ejecutar_politica_robot as R  # noqa: E402

PRUEBA = [(4, "femur1"), (5, "femur2"), (6, "femur3"), (7, "femur4"), (9, "tibia2"), (11, "tibia4")]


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
        for i, nombre in PRUEBA:
            ti = time.time()
            while time.time() - ti < 4.0:
                g = list(base)
                g[i] = int(round(min(base[i] + 10 * np.sin(np.pi * (time.time() - ti)), 180)))
                enviar(g, nombre)
            for _ in range(25):
                enviar(base, "quieto")
    finally:
        os.write(fd, b"X\n"); time.sleep(0.2); os.close(fd); f.close()
        print("Registro:", a.salida)


if __name__ == "__main__":
    main()
