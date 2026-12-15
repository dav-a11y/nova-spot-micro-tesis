#!/usr/bin/env python3
"""¿Cuánto de levantarse/acostarse puede hacer el robot físico? (3-dic-2026)

Convierte la trayectoria base de postura_env (s = 1 de pie, s = 0 acostado) a grados de servo con la misma
conversión del ejecutor del robot (ejecutar_politica_robot.a_grados_servo: BASE, signos y calibración) y
marca qué servos se salen de lo que el robot permite: topes de cada canal (TOPE_MIN/TOPE_MAX), ±45° de la
base en el modo @ del firmware y 0-180° del propio servo. La tibia 1 no se cuenta (en el robot copia a la 2).
No abre el puerto serie.
"""
import sys
from pathlib import Path

import numpy as np

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parents[1] / "06_Aprendizaje_PPO" / "entrenamiento_real_20261016"))
sys.path.insert(0, str(HERE))
import ejecutar_politica_robot as R  # noqa: E402
from postura_env import ALTURA_ACOSTADO, ALTURA_PIE, postura  # noqa: E402

NOMBRES = ["C1", "C2", "C3", "C4", "F1", "F2", "F3", "F4", "T1", "T2", "T3", "T4"]
lo, hi = list(R.TOPE_MIN), list(R.TOPE_MAX)
R.TOPE_MIN, R.TOPE_MAX = [-999] * 12, [999] * 12     # sin recorte, para ver lo que se pediría
print("   s   altura   F1  F2  F3  F4 | T2  T3  T4   fuera de topes          fuera de 0-180°")
alcanzable = None
for s in np.round(np.arange(1.0, -0.001, -0.05), 2):
    g = R.a_grados_servo(postura(s))
    tope = [NOMBRES[i] for i in range(4, 12) if i != 8
            and not max(lo[i], R.BASE[i] - 45) <= g[i] <= min(hi[i], R.BASE[i] + 45)]
    servo = [NOMBRES[i] for i in range(4, 12) if i != 8 and not 0 <= g[i] <= 180]
    h = ALTURA_ACOSTADO + s * (ALTURA_PIE - ALTURA_ACOSTADO)
    if not tope:
        alcanzable = (s, h)
    print(f"{s:5.2f}  {h*100:5.1f} cm  {g[4]:3d} {g[5]:3d} {g[6]:3d} {g[7]:3d} | {g[9]:3d} {g[10]:3d} {g[11]:3d}   "
          f"{','.join(tope) or '-':22s}  {','.join(servo) or '-'}")
print(f"\nPostura más baja sin recorte: s = {alcanzable[0]:.2f} (cuerpo a ~{alcanzable[1]*100:.1f} cm; acostado = "
      f"{ALTURA_ACOSTADO*100:.1f} cm).")
