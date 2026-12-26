"""Pruebas de los entornos paralelos del MAPPO (recolección dentro de cada proceso)."""
import sys
from pathlib import Path

import numpy as np
import pytest

pytest.importorskip("mujoco")
torch = pytest.importorskip("torch")
CODIGO = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(CODIGO / "entornos")); sys.path.insert(0, str(CODIGO / "mappo"))
from entornos_paralelos import EntornosParalelos  # noqa: E402
from locomocion_multiagente import Configuracion, LocomocionMultiagente  # noqa: E402
from redes import CANDIDATAS, ActorPata  # noqa: E402

CFG = dict(modo_accion="residuo", duracion_s=0.5)          # episodios de 25 pasos: fuerza truncados y reinicios


def test_recoleccion_en_proceso_igual_a_bucle_local():
    """2 procesos × 2 entornos deben dar exactamente la misma trayectoria que el bucle hecho a mano."""
    torch.manual_seed(0)
    envs = EntornosParalelos(2, 2, semilla=3, cfg=CFG, capas_actor=CANDIDATAS["B"])
    try:
        P0, G0 = envs.obs_inicial()
        actor = ActorPata(P0.shape[2], 4, CANDIDATAS["B"])
        media, var = torch.zeros(P0.shape[2]), torch.ones(P0.shape[2])
        T = 40
        P, G, A, LP, R, TE, TR, finales, eps, (Pu, Gu) = envs.recolectar(actor.state_dict(), media, var, T)
    finally:
        envs.cerrar()
    assert P.shape == (T, 4) + P0.shape[1:] and G.shape == (T, 4, G0.shape[1])
    assert A.shape == (T, 4, 4, 4) and LP.shape == (T, 4, 4) and R.shape == (T, 4)
    assert TR.any() and len(finales) == int((TR & ~TE).sum()) and len(eps) == int((TR | TE).sum())
    np.testing.assert_array_equal(P[0], P0)

    # el mismo cálculo, a mano, para el proceso 1 (entornos globales 2 y 3)
    semillas = [3 * 1000 + 2, 3 * 1000 + 3]
    locales = [LocomocionMultiagente(Configuracion(**CFG), semilla=s) for s in semillas]
    obs = [e.reset() for e in locales]
    torch.manual_seed(semillas[0])
    for t in range(T):
        p = np.stack([o["patas"] for o in obs])
        np.testing.assert_allclose(P[t, 2:], p, rtol=0, atol=0)
        with torch.no_grad():
            dist = actor.distribucion(torch.from_numpy(p))
            acc = dist.sample()
        np.testing.assert_allclose(A[t, 2:], acc.numpy(), atol=0)
        for k, e in enumerate(locales):
            o, r, te, tr, _ = e.paso(acc.clamp(-1, 1).numpy()[k])
            assert R[t, 2 + k] == np.float32(r) and TE[t, 2 + k] == te and TR[t, 2 + k] == tr
            obs[k] = e.reset() if (te or tr) else o
    np.testing.assert_array_equal(Pu[2:], np.stack([o["patas"] for o in obs]))


def test_final_de_truncado_es_la_observacion_antes_del_reinicio():
    envs = EntornosParalelos(1, 1, semilla=5, cfg=CFG, capas_actor=CANDIDATAS["B"])
    try:
        P0, _ = envs.obs_inicial()
        actor = ActorPata(P0.shape[2], 4, CANDIDATAS["B"])
        *_, TE, TR, finales, _, _ = envs.recolectar(actor.state_dict(), torch.zeros(P0.shape[2]),
                                                    torch.ones(P0.shape[2]), 30)
    finally:
        envs.cerrar()
    for t, n, g in finales:
        assert TR[t, n] and not TE[t, n] and np.isfinite(g).all()
