#!/usr/bin/env python3
"""Control continuo de la tibia 1: lee /tmp/tibia1_ctrl ("centro amplitud periodo_s", p. ej. "40 2 2"; "fin" la devuelve a 100° y termina) con las demás sostenidas y registra órdenes y
sensores, para separar fallo de motor y de sensor (30-nov-2026).
Uso: grabar_caminata.py --nombre diag --ejecutor diagnostico/mover_una_por_una.py -- """
import argparse, csv, os, sys, time
from pathlib import Path

import numpy as np

sys.path.insert(0, str(Path(__file__).resolve().parents[3] / "06_Aprendizaje_PPO" / "entrenamiento_real_20261016"))
import ejecutar_politica_robot as R  # noqa: E402
R.BASE[8] = 40   # 30-nov: arranca ya doblada, sin pasar por 100°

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
        def leer():
            try:
                t = open("/tmp/tibia1_ctrl").read().split()
                return None if t and t[0] == "fin" else (float(t[0]), float(t[1]), float(t[2]))
            except (OSError, ValueError, IndexError):
                return (40.0, 0.0, 2.0)
        c = leer() or (40.0, 0.0, 2.0)
        ir(int(round(c[0])), 1, 0, "doblar")
        ti = time.time()
        while True:
            c = leer()
            if c is None:
                break
            g[8] = int(round(max(12, min(100, c[0] + c[1] * np.sin(2 * np.pi * (time.time() - ti) / c[2])))))
            enviar(g, "ctrl_%g_%g_%g" % c)
        pass  # 30-nov: al terminar NO vuelve a 100°
    finally:
        os.write(fd, b"X\n"); time.sleep(0.2); os.close(fd); f.close()
        print("Registro:", a.salida)


if __name__ == "__main__":
    main()
