#!/usr/bin/env python3
"""Deja los 12 servos desactivados y registra la telemetría DATA (16 canales del multiplexor) mientras
se acomodan las patas a mano (30-nov-2026). Abrir el puerto reinicia el Uno, que arranca con el PWM apagado."""
import csv, sys, time, os
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parents[3] / "06_Aprendizaje_PPO" / "entrenamiento_real_20261016"))
import ejecutar_politica_robot as R  # noqa: E402

salida = Path(sys.argv[1]); fin = time.time() + 1800
fd = R.abrir("/dev/ttyACM0"); lec = R.Lector(fd)
time.sleep(2.0); os.write(fd, b"x")
with salida.open("w", newline="") as f:
    w = csv.writer(f); w.writerow(["hora", "estado", *[f"C{k}" for k in range(16)]])
    while time.time() < fin and not salida.with_suffix(".parar").exists():
        l = lec.linea(timeout=2.0)
        if l and l.startswith("DATA,"):
            v = l.split(",")
            w.writerow([round(time.time(), 2), v[2], *v[-16:]]); f.flush()
os.close(fd)
