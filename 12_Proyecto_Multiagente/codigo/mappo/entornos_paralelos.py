"""Entornos en paralelo para el MAPPO: varios procesos, y VARIOS entornos por proceso (fase 2, aceleración).

Antes cada proceso tenía un solo entorno y en cada paso mandaba por la tubería un diccionario por entorno: con 6
entornos el MAPPO llegaba a unos 930 pasos/s, aunque un entorno solo da ~1 700 pasos/s. Ahora:
  · cada proceso avanza K entornos seguidos y devuelve **arreglos apilados** (un solo mensaje por proceso y paso);
  · `recolectar`: cada proceso ejecuta **su propia copia del actor** durante T pasos sin sincronizarse con el
    proceso principal, y devuelve la trayectoria entera; el crítico se evalúa después en un solo lote (las redes no
    cambian durante la recolección, así que el resultado es el mismo que paso a paso);
  · el reinicio automático ocurre dentro del proceso; si el episodio se truncó por tiempo, se devuelve también la
    observación global final para que el entrenamiento sume γ·V(s_final) **en lote**.

Resultado de `paso(acciones)` con acciones (N, 4, 4):
  patas (N, 4, DO), global (N, DG), recompensa (N,), terminado (N,), truncado (N,),
  global_final (N, DG) (válida solo donde truncado y no terminado), episodios: lista de (largo, retorno, motivo).
"""
from __future__ import annotations

import multiprocessing as mp
import sys
from pathlib import Path

import numpy as np

CODIGO = Path(__file__).resolve().parents[1]


def _trabajador(conexion, semillas: list, cfg: dict, capas_actor):
    sys.path.insert(0, str(CODIGO / "entornos")); sys.path.insert(0, str(CODIGO / "mappo"))
    import torch
    torch.set_num_threads(1)
    torch.manual_seed(semillas[0])
    actor = None
    from locomocion_multiagente import Configuracion, LocomocionMultiagente
    envs = [LocomocionMultiagente(Configuracion(**cfg), semilla=s) for s in semillas]
    obs = [e.reset() for e in envs]
    K = len(envs)
    largo, suma = np.zeros(K, int), np.zeros(K)
    while True:
        orden, datos = conexion.recv()
        if orden == "paso":
            P = np.empty((K,) + obs[0]["patas"].shape, np.float32)
            G = np.empty((K,) + obs[0]["global"].shape, np.float32)
            GF = np.zeros_like(G)
            R, TE, TR = np.zeros(K, np.float32), np.zeros(K, bool), np.zeros(K, bool)
            eps = []
            for k, e in enumerate(envs):
                o, r, te, tr, info = e.paso(datos[k])
                largo[k] += 1; suma[k] += r
                if te or tr:
                    if tr and not te:
                        GF[k] = o["global"]
                    eps.append((int(largo[k]), float(suma[k]), info["motivo"]))
                    o = e.reset(); largo[k], suma[k] = 0, 0.0
                P[k], G[k], R[k], TE[k], TR[k] = o["patas"], o["global"], r, te, tr
                obs[k] = o
            conexion.send((P, G, R, TE, TR, GF, eps))
        elif orden == "recolectar":
            # el proceso ejecuta el actor por su cuenta durante T pasos (sin esperar al proceso principal)
            estado, media, var, T = datos
            if actor is None:
                from redes import ActorPata
                actor = ActorPata(obs[0]["patas"].shape[1], envs[0].N_ACCION, capas_actor)
                torch.manual_seed(semillas[0])             # crear el actor gasta azar: muestreo reproducible
            actor.load_state_dict(estado)
            desv = torch.sqrt(var + 1e-8)
            P = np.empty((T, K) + obs[0]["patas"].shape, np.float32)
            G = np.empty((T, K) + obs[0]["global"].shape, np.float32)
            A = np.empty((T, K) + (obs[0]["patas"].shape[0], envs[0].N_ACCION), np.float32)
            LP = np.empty((T, K, obs[0]["patas"].shape[0]), np.float32)
            R, TE, TR = np.zeros((T, K), np.float32), np.zeros((T, K), bool), np.zeros((T, K), bool)
            finales, eps = [], []
            for t in range(T):
                P[t] = np.stack([o["patas"] for o in obs]); G[t] = np.stack([o["global"] for o in obs])
                with torch.no_grad():
                    dist = actor.distribucion((torch.from_numpy(P[t]) - media) / desv)
                    acc = dist.sample()
                    LP[t] = dist.log_prob(acc).sum(-1).numpy()
                A[t] = acc.numpy()
                acc_env = acc.clamp(-1, 1).numpy()
                for k, e in enumerate(envs):
                    o, r, te, tr, info = e.paso(acc_env[k])
                    largo[k] += 1; suma[k] += r
                    R[t, k], TE[t, k], TR[t, k] = r, te, tr
                    if te or tr:
                        if tr and not te:
                            finales.append((t, k, o["global"]))
                        eps.append((int(largo[k]), float(suma[k]), info["motivo"]))
                        o = e.reset(); largo[k], suma[k] = 0, 0.0
                    obs[k] = o
            ult = (np.stack([o["patas"] for o in obs]), np.stack([o["global"] for o in obs]))
            conexion.send((P, G, A, LP, R, TE, TR, finales, eps, ult))
        elif orden == "obs":
            conexion.send((np.stack([o["patas"] for o in obs]), np.stack([o["global"] for o in obs])))
        elif orden == "fin":
            conexion.close()
            return


class EntornosParalelos:
    """`procesos` procesos con `por_proceso` entornos cada uno: N = procesos × por_proceso entornos en total."""

    def __init__(self, procesos: int, por_proceso: int, semilla: int, cfg: dict, capas_actor=None):
        ctx = mp.get_context("fork")
        self.con, self.proc = [], []
        self.n = procesos * por_proceso
        self.cortes = [(p * por_proceso, (p + 1) * por_proceso) for p in range(procesos)]
        for p in range(procesos):
            a, b = ctx.Pipe()
            semillas = [semilla * 1000 + p * por_proceso + k for k in range(por_proceso)]
            pr = ctx.Process(target=_trabajador, args=(b, semillas, cfg, capas_actor), daemon=True)
            pr.start()
            self.con.append(a); self.proc.append(pr)

    def obs_inicial(self):
        for c in self.con:
            c.send(("obs", None))
        res = [c.recv() for c in self.con]
        return np.concatenate([r[0] for r in res]), np.concatenate([r[1] for r in res])

    def paso(self, acciones: np.ndarray):
        for c, (i, j) in zip(self.con, self.cortes):
            c.send(("paso", acciones[i:j]))
        res = [c.recv() for c in self.con]
        unir = [np.concatenate([r[m] for r in res]) for m in range(6)]
        episodios = [e for r in res for e in r[6]]
        return (*unir, episodios)

    def recolectar(self, estado_actor: dict, media, var, T: int):
        """Cada proceso corre T pasos con su copia del actor. Devuelve arreglos (T, N, …), la lista de
        observaciones globales finales de los truncados [(t, n, global)], los episodios terminados y la última
        observación (patas (N, 4, DO), global (N, DG))."""
        for c in self.con:
            c.send(("recolectar", (estado_actor, media, var, T)))
        res = [c.recv() for c in self.con]
        unir = [np.concatenate([r[m] for r in res], axis=1) for m in range(7)]
        finales = [(t, i + k, g) for r, (i, _) in zip(res, self.cortes) for (t, k, g) in r[7]]
        episodios = [e for r in res for e in r[8]]
        ult = (np.concatenate([r[9][0] for r in res]), np.concatenate([r[9][1] for r in res]))
        return (*unir, finales, episodios, ult)

    def cerrar(self):
        for c in self.con:
            try:
                c.send(("fin", None))
            except (BrokenPipeError, OSError):
                pass
        for p in self.proc:
            p.join(timeout=2)
