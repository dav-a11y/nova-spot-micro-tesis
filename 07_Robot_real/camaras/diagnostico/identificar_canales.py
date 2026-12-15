#!/usr/bin/env python3
"""Orden '!' del firmware: mueve una sola articulación (±10° alrededor de su base) con las demás sin
fuerza, las 12 una tras otra, registrando la telemetría DATA (30-nov-2026)."""
import argparse, csv, os, sys, time
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parents[3] / "06_Aprendizaje_PPO" / "entrenamiento_real_20261016"))
import ejecutar_politica_robot as R  # noqa: E402

ap = argparse.ArgumentParser(); ap.add_argument("--salida", type=Path, required=True)
a, _ = ap.parse_known_args()
fd = R.abrir("/dev/ttyACM0"); lec = R.Lector(fd)
time.sleep(3.0); os.read(fd, 4096)
f = a.salida.open("w", newline=""); w = csv.writer(f)
w.writerow(["t", "indice", "estado", *[f"C{k}" for k in range(16)]])
t0 = time.time(); a.salida.with_suffix(".inicio.txt").write_text(f"{t0:.6f}\n")


def escuchar(seg, i):
    fin = time.time() + seg
    while time.time() < fin:
        l = lec.linea(timeout=0.5)
        if l and l.startswith("DATA,"):
            v = l.split(",")
            if len(v) >= 31:
                w.writerow([round(time.time() - t0, 3), i, v[2], *v[-16:]])


try:
    escuchar(2.0, -1)
    for i, c in enumerate("0123456789ab"):
        os.write(fd, b"!" + c.encode()); escuchar(7.5, i); escuchar(1.5, -1)
finally:
    os.write(fd, b"x"); time.sleep(0.3); os.close(fd); f.close()
    print("Registro:", a.salida)
