#!/usr/bin/env python3
"""Mueve la coxa 2 y luego la coxa 3, tres veces cada una, con registro de sensores (30-nov-2026).
Usa el modo '+' del firmware (aplica las coxas). Coxa 2: 34-50°. Coxa 3: 54-64° (no subir: toca la pata 1)."""
import argparse, csv, os, sys, time
from pathlib import Path

import numpy as np

sys.path.insert(0, str(Path(__file__).resolve().parents[3] / "06_Aprendizaje_PPO" / "entrenamiento_real_20261016"))
import ejecutar_politica_robot as R  # noqa: E402


def main():
    ap = argparse.ArgumentParser(); ap.add_argument("--salida", type=Path, required=True)
    a, _ = ap.parse_known_args()
    fd = R.abrir("/dev/ttyACM0"); lec = R.Lector(fd)
    time.sleep(2.0); os.read(fd, 4096); os.write(fd, b"+")
    while True:
        l = lec.linea(timeout=8.0)
        if l is None:
            sys.exit("El Uno no respondió STREAM_LISTO")
        if l.startswith("STREAM_LISTO"):
            break
    f = a.salida.open("w", newline=""); w = csv.writer(f)
    w.writerow(["t", "articulacion", *[f"orden_{i}" for i in range(12)], *R.SENSORES])
    t0 = time.time(); a.salida.with_suffix(".inicio.txt").write_text(f"{t0:.6f}\n")
    base = list(R.BASE)

    def tramo(seg, nombre, i=None, centro=0, amp=0):
        ti = time.time()
        while time.time() - ti < seg:
            g = list(base)
            if i is not None:
                g[i] = int(round(centro + amp * np.sin(2 * np.pi * (time.time() - ti) / 3.0)))
            os.write(fd, ("S," + ",".join(map(str, g)) + "\n").encode())
            l = lec.linea(timeout=0.3)
            v = l.split(",")[2:] if l and l.startswith("R,") else []
            w.writerow([round(time.time() - t0, 3), nombre, *g, *v]); time.sleep(0.03)

    try:
        tramo(3, "quieto")
        tramo(9, "coxa2", 1, 42, 8)
        tramo(3, "quieto")
        tramo(2, "baja3", 2, 59, 0)
        tramo(9, "coxa3", 2, 59, 5)
        tramo(3, "quieto")
    finally:
        os.write(fd, b"X\n"); time.sleep(0.2); os.close(fd); f.close()
        print("Registro:", a.salida)


if __name__ == "__main__":
    main()
