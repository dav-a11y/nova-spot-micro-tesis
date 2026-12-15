#!/usr/bin/env python3
"""Con todo en la base, mueve cada tibia por separado: +20° y -20° de servo (recortado al tope), dos
veces, para ver en las cámaras hacia dónde va cada pie (30-nov-2026)."""
import argparse, csv, os, sys, time
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parents[3] / "06_Aprendizaje_PPO" / "entrenamiento_real_20261016"))
import ejecutar_politica_robot as R  # noqa: E402

ap = argparse.ArgumentParser(); ap.add_argument("--salida", type=Path, required=True)
a, _ = ap.parse_known_args()
fd = R.abrir("/dev/ttyACM0"); lec = R.Lector(fd)
time.sleep(2.5); os.read(fd, 4096); os.write(fd, b"@")
while True:
    l = lec.linea(timeout=10.0)
    if l is None:
        sys.exit("sin STREAM_LISTO")
    if l.startswith("STREAM_LISTO"):
        break
f = a.salida.open("w", newline=""); w = csv.writer(f); w.writerow(["t", "fase"])
t0 = time.time(); a.salida.with_suffix(".inicio.txt").write_text(f"{t0:.6f}\n")
g = list(R.BASE)


def tramo(i, destino, fase, seg=1.6):
    ti = time.time()
    while time.time() - ti < seg:
        if i is not None and g[i] != destino:
            g[i] += max(-2, min(2, destino - g[i]))
        os.write(fd, ("S," + ",".join(map(str, g)) + "\n").encode()); lec.linea(timeout=0.3)
        w.writerow([round(time.time() - t0, 3), fase]); time.sleep(0.03)


try:
    tramo(None, 0, "quieto", 2)
    for i, n in [(8, "t1"), (9, "t2"), (10, "t3"), (11, "t4")]:
        b = R.BASE[i]; mas, menos = min(b + 20, R.TOPE_MAX[i]), max(b - 20, R.TOPE_MIN[i])
        for _ in range(2):
            tramo(i, mas, n + "mas"); tramo(i, menos, n + "menos")
        tramo(i, b, "quieto", 1.2)
finally:
    os.write(fd, b"X\n"); time.sleep(0.2); os.close(fd); f.close()
    print("Registro:", a.salida)
