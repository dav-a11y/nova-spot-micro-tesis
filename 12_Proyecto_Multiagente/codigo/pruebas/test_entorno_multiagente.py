"""Pruebas del entorno de locomoción multiagente."""
import sys
from pathlib import Path

import numpy as np
import pytest

mujoco = pytest.importorskip("mujoco")
sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "entornos"))
from locomocion_multiagente import Configuracion, LocomocionMultiagente  # noqa: E402


def test_formas():
    env = LocomocionMultiagente(semilla=1)
    obs = env.reset()
    assert obs["patas"].shape == (4, env.dim_obs_pata)
    assert obs["global"].shape == (env.dim_obs_global,)
    assert np.isfinite(obs["global"]).all()


def test_recompensa_nunca_negativa_y_las_12_articulaciones_se_mueven():
    env = LocomocionMultiagente(semilla=2)
    env.reset()
    q, rs = [], []
    for _ in range(300):
        obs, r, term, trunc, info = env.paso(np.zeros((4, 4)))           # residuo 0 = marcha nominal fluida
        rs.append(r); q.append(env.lect["q"])
        if term:
            env.reset()
    assert min(rs) >= 0.0 and np.mean(rs) > 0.5
    rango = np.ptp(np.array(q), axis=0)
    assert np.all(rango > np.radians(2))                                # ninguna articulación queda fija


def test_caida_termina_el_episodio():
    env = LocomocionMultiagente(semilla=3)
    env.reset()
    terminado = False
    for _ in range(300):
        env.fuerza, env.empujon = np.array([0.0, 80.0, 0.0]), 5         # empujón enorme y sostenido
        _, _, terminado, _, info = env.paso(np.zeros((4, 4)))
        if terminado:
            break
    assert terminado and info["motivo"]


def test_se_trunca_por_tiempo():
    env = LocomocionMultiagente(Configuracion(duracion_s=0.5, prob_empujon=0.0), semilla=4)
    env.reset()
    trunc = False
    for _ in range(100):
        _, _, term, trunc, _ = env.paso(np.zeros((4, 4)))
        if term or trunc:
            break
    assert trunc


def test_modo_absoluto():
    env = LocomocionMultiagente(Configuracion(modo_accion="absoluto"), semilla=5)
    env.reset()
    _, r, _, _, _ = env.paso(np.zeros((4, 4)))
    assert r >= 0
