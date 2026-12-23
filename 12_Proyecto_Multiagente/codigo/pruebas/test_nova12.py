"""Pruebas del modelo Nova12 (fase 1): se sostiene de pie, la impedancia cambia y los sensores leen bien."""
import sys
from pathlib import Path

import numpy as np
import pytest

mujoco = pytest.importorskip("mujoco")
sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "robots"))
from nova12 import KP_RANGO, RAYO_MAX, Nova12  # noqa: E402


def de_pie(robot, segundos=3.0, kp=None):
    for _ in range(int(segundos / robot.dt)):
        robot.paso(robot.postura_pie, kp)
    return robot.lecturas()


def test_se_sostiene_de_pie():
    r = Nova12()
    lect = de_pie(r)
    assert 0.18 < lect["altura"] < 0.28
    assert lect["contacto"].sum() == 4                        # las 4 patas apoyadas
    assert lect["gravedad"][2] < -0.98                        # cuerpo casi nivelado


def test_impedancia_variable():
    r = Nova12()
    r.fijar_impedancia(np.full(12, 1000.0))                   # fuera de rango → se recorta
    assert np.all(r.kp == KP_RANGO[1])
    blando = de_pie(Nova12(), kp=np.full(4, KP_RANGO[0]))["altura"]
    firme = de_pie(Nova12(), kp=np.full(4, KP_RANGO[1]))["altura"]
    assert firme > blando                                      # más rigidez → se hunde menos


def test_rayos_ven_el_suelo():
    lect = de_pie(Nova12(), 1.0)
    assert lect["rayos"].shape == (12,)
    assert np.all(lect["rayos"] < RAYO_MAX) and np.all(lect["rayos"] > 0.1)   # el suelo plano, a la altura del cuerpo


def test_empujon_y_recuperacion():
    r = Nova12()
    de_pie(r, 1.0)
    r.empujar(np.array([0.0, 8.0, 0.0]))
    r.paso(r.postura_pie)
    r.empujar(np.zeros(3))
    lect = de_pie(r, 2.0)
    assert lect["altura"] > 0.15                               # un empujón lateral moderado no lo tumba de pie


def test_observacion_por_pata():
    r = Nova12()
    lect = r.lecturas()
    obs = [r.observacion_pata(i, lect, [0.1, 0, 0, 0.2, 2.0, 0.5, 0.04, 0, 0.5, 0.5, 0], np.zeros(16)) for i in range(4)]
    assert len({o.shape for o in obs}) == 1 and obs[0].shape[0] == 3 + 3 + 1 + 3 + 3 + 11 + 4 + 4 + 8
    assert not np.allclose(obs[0], obs[1])                    # cada pata se distingue (identificador y vecinas)
