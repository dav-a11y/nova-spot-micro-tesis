"""Pruebas de la marcha nominal y del recorrido teclado → robot (fase 1)."""
import math
import sys
from pathlib import Path

import numpy as np
import pytest

mujoco = pytest.importorskip("mujoco")
CODIGO = Path(__file__).resolve().parents[1]
for sub in ("comandos", "robots", "marchas"):
    sys.path.insert(0, str(CODIGO / sub))
from interfaz_comando import Comando, GestorComandos  # noqa: E402
from marchas_nominales import MarchaNominal, cinematica_directa, cinematica_inversa  # noqa: E402
from nova12 import Nova12  # noqa: E402


def test_cinematica_ida_y_vuelta():
    for x, z in [(0.016, -0.233), (0.05, -0.20), (-0.03, -0.18)]:
        t1, t2 = cinematica_inversa(x, z)
        xx, zz = cinematica_directa(t1, t2)
        assert math.isclose(x, xx, abs_tol=1e-6) and math.isclose(z, zz, abs_tol=1e-6)


def test_postura_de_pie_coincide_con_el_modelo():
    t1, t2 = cinematica_inversa(0.016, -0.233)
    assert abs(t1 - 0.42) < 0.02 and abs(t2 + 0.84) < 0.02


def caminar(marcha, segundos, vx=0.0, giro=0.0):
    robot, gestor, nominal = Nova12(), GestorComandos(dt=0.02), MarchaNominal()
    x0 = robot.lecturas()["pos"][0]
    for _ in range(int(segundos / robot.dt)):
        c = gestor.actualizar(Comando(vx=vx, giro=giro, marcha=marcha))
        robot.paso(nominal.paso(robot.dt, c, gestor.parametros_marcha()))
    lect = robot.lecturas()
    return lect["pos"][0] - x0, lect["altura"]


def test_trote_avanza_sin_caer():
    avance, altura = caminar("trote", 6.0, vx=0.3)
    assert avance > 0.15 and altura > 0.15


def test_quieto_no_se_mueve():
    avance, altura = caminar("gateo", 3.0)
    assert abs(avance) < 0.03 and altura > 0.15
