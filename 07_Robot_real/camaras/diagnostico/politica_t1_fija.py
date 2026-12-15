#!/usr/bin/env python3
"""Ejecuta ejecutar_politica_robot.py con la tibia 1 (índice 8) fija en T1 grados (por defecto 40) y, con
C2_FIJA=1, la coxa 2 fija en su base. Pedido del operador el 30-nov-2026.

Uso: T1=40 C2_FIJA=1 grabar_caminata.py --ejecutor $PWD/diagnostico/politica_t1_fija.py -- --politica <ruta absoluta>
(el ejecutor corre desde diagnostico/: la política debe ir en ruta absoluta).
"""
import os
import pathlib
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[3] / "06_Aprendizaje_PPO" / "entrenamiento_real_20261016"))
import ejecutar_politica_robot as R  # noqa: E402

T1 = int(os.environ.get("T1", "40"))
R.BASE[8] = T1   # también la orden inicial: la tibia 1 no pasa por 100°
C2_FIJA = os.environ.get("C2_FIJA", "0") == "1"
_orig = R.a_grados_servo


def a_grados_servo(q):
    out = _orig(q)
    out[8] = T1
    if C2_FIJA:
        # La variante 4 del firmware suma +12° a la coxa 2 en el modo «+» (galope, pace): se resta para que quede
        # fija en su base (42°). En el modo «@» el firmware ignora las coxas y las sostiene él mismo.
        out[1] = R.BASE[1] - 12
    return out


R.a_grados_servo = a_grados_servo

# El panel web lee el CSV mientras se escribe: se escribe línea a línea (como la copia del panel del ejecutor).
_abrir = pathlib.Path.open


def _abrir_linea(self, mode="r", buffering=-1, *a, **k):
    if "w" in mode and self.suffix == ".csv" and buffering == -1:
        buffering = 1
    return _abrir(self, mode, buffering, *a, **k)


pathlib.Path.open = _abrir_linea

if __name__ == "__main__":
    R.main()
