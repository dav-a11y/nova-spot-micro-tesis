#!/usr/bin/env python3
"""Lee los 16 canales del multiplexor y los 16 puertos de encoder con las articulaciones en su base,
sin mover nada más (modo '$' del firmware, 30-nov-2026)."""
import os, sys, time
from pathlib import Path
import numpy as np
sys.path.insert(0, str(Path(__file__).resolve().parents[3] / "06_Aprendizaje_PPO" / "entrenamiento_real_20261016"))
import ejecutar_politica_robot as R  # noqa: E402

fd = R.abrir("/dev/ttyACM0"); lec = R.Lector(fd)
time.sleep(2.0); os.read(fd, 4096); os.write(fd, b"$")
while True:
    l = lec.linea(timeout=8.0)
    if l is None:
        sys.exit("El Uno no respondió")
    if l.startswith("STREAM_LISTO"):
        break
filas = []
t = time.time()
try:
    while time.time() - t < 6:
        os.write(fd, ("S," + ",".join(map(str, R.BASE)) + "\n").encode())
        l = lec.linea(timeout=0.6)
        if l and l.startswith("R,"):
            v = l.split(",")[2:]
            if len(v) >= 32:
                filas.append([float(x) for x in v[-32:]])
finally:
    os.write(fd, b"X\n"); time.sleep(0.2); os.close(fd)
a = np.array(filas)
print("lecturas:", len(a))
for k in range(16):
    c = a[:, k]
    print(f"MUX C{k:<2d} mediana {np.median(c):6.0f}  variación {np.percentile(c,95)-np.percentile(c,5):5.0f}")
for k in range(16):
    c = a[:, 16 + k]
    tca, ch = ("0x70" if k < 8 else "0x71"), k % 8
    est = "sin respuesta" if np.median(c) < 0 else f"{np.median(c):6.0f}  variación {np.percentile(c,95)-np.percentile(c,5):5.0f}  falla {100*np.mean(c<0):3.0f}%"
    print(f"TCA {tca}/{ch}: {est}")
