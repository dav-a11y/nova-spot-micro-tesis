#!/usr/bin/env python3
"""Entrenamiento MAPPO de la locomoción del Nova (fase 2): un agente por pata, crítico central.

  · N entornos en procesos paralelos (por defecto 11, uno por hilo dejando uno libre); la red corre en el proceso
    principal con PyTorch en la CPU.
  · MAPPO (Yu et al., 2022): las 4 patas comparten el actor y la recompensa común; la ventaja (GAE) se calcula con el
    crítico central y es la misma para las 4 patas; cada pata tiene su propio cociente de probabilidades.
  · Actor y crítico con optimizadores y recortes de gradiente SEPARADOS: el error del crítico no le quita gradiente
    al actor. Valor normalizado (media y desviación móviles de los retornos).
  · Al truncar por tiempo se suma γ·V(s_final): "se acabó el tiempo" no se confunde con "se cayó".
  · Registro por iteración (progreso.csv): recompensa por paso, duración de episodios, KL del actor, pérdidas,
    desviación de la acción, pasos/s. Si la KL queda < 1e-6 o la duración de los episodios baja, algo está mal.

Uso:
  .venv-mujoco/bin/python 12_Proyecto_Multiagente/codigo/mappo/entrenar.py --salida corridas/prueba \
      --modo residuo --minutos 10 [--candidata B] [--semilla 1]
"""
from __future__ import annotations

import argparse
import csv
import json
import multiprocessing as mp
import sys
import time
from pathlib import Path

import numpy as np
import torch

CODIGO = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(CODIGO / "entornos")); sys.path.insert(0, str(CODIGO / "mappo"))
from redes import CANDIDATAS, ActorPata, CriticoCentral, Normalizador  # noqa: E402


# ── trabajador: un entorno en su propio proceso ───────────────────────────────────────────────────────────────────
def trabajador(conexion, semilla: int, cfg: dict):
    torch.set_num_threads(1)
    from locomocion_multiagente import Configuracion, LocomocionMultiagente
    env = LocomocionMultiagente(Configuracion(**cfg), semilla=semilla)
    obs = env.reset()
    largo, suma = 0, 0.0
    while True:
        orden, datos = conexion.recv()
        if orden == "paso":
            o, r, term, trunc, info = env.paso(datos)
            largo += 1; suma += r
            final = None
            fin_ep = None
            if term or trunc:
                final = o["global"] if trunc and not term else None
                fin_ep = (largo, suma, info["motivo"])
                o = env.reset(); largo, suma = 0, 0.0
            conexion.send((o, r, term, trunc, final, fin_ep))
        elif orden == "obs":
            conexion.send(obs)
        elif orden == "fin":
            conexion.close(); return


class Entornos:
    def __init__(self, n: int, semilla: int, cfg: dict):
        ctx = mp.get_context("fork")
        self.con, self.proc = [], []
        for k in range(n):
            a, b = ctx.Pipe()
            p = ctx.Process(target=trabajador, args=(b, semilla * 1000 + k, cfg), daemon=True)
            p.start(); self.con.append(a); self.proc.append(p)

    def obs_inicial(self):
        for c in self.con:
            c.send(("obs", None))
        return [c.recv() for c in self.con]

    def paso(self, acciones):
        for c, a in zip(self.con, acciones):
            c.send(("paso", a))
        return [c.recv() for c in self.con]

    def cerrar(self):
        for c in self.con:
            c.send(("fin", None))


def apilar(obs_lista):
    return (torch.as_tensor(np.stack([o["patas"] for o in obs_lista])),
            torch.as_tensor(np.stack([o["global"] for o in obs_lista])))


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--salida", type=Path, required=True)
    ap.add_argument("--modo", choices=("residuo", "absoluto"), default="residuo")
    ap.add_argument("--candidata", choices=tuple(CANDIDATAS), default="B")
    ap.add_argument("--semilla", type=int, default=1)
    ap.add_argument("--entornos", type=int, default=11)
    ap.add_argument("--pasos-iter", type=int, default=128, help="pasos por entorno por iteración")
    ap.add_argument("--minutos", type=float, default=10.0)
    ap.add_argument("--pasos-max", type=float, default=1e12)
    ap.add_argument("--lr-actor", type=float, default=3e-4)
    ap.add_argument("--lr-critico", type=float, default=5e-4)
    ap.add_argument("--epocas", type=int, default=5)
    ap.add_argument("--minilotes", type=int, default=4)
    ap.add_argument("--clip", type=float, default=0.2)
    ap.add_argument("--gamma", type=float, default=0.99)
    ap.add_argument("--lam", type=float, default=0.95)
    ap.add_argument("--entropia", type=float, default=0.0)
    ap.add_argument("--continuar", type=Path)
    a = ap.parse_args()
    torch.manual_seed(a.semilla); np.random.seed(a.semilla)
    torch.set_num_threads(1)
    a.salida.mkdir(parents=True, exist_ok=True)
    cfg = dict(modo_accion=a.modo)
    envs = Entornos(a.entornos, a.semilla, cfg)
    op, og = apilar(envs.obs_inicial())
    N, P, DO = op.shape
    DG, DA = og.shape[1], 4
    actor, critico = ActorPata(DO, DA, CANDIDATAS[a.candidata]), CriticoCentral(DG)
    norm_p, norm_g, norm_v = Normalizador((DO,)), Normalizador((DG,)), Normalizador(())
    opt_a = torch.optim.Adam(actor.parameters(), lr=a.lr_actor, eps=1e-5)
    opt_c = torch.optim.Adam(critico.parameters(), lr=a.lr_critico, eps=1e-5)
    pasos_tot, it = 0, 0
    if a.continuar:
        e = torch.load(a.continuar)
        actor.load_state_dict(e["actor"]); critico.load_state_dict(e["critico"])
        norm_p.cargar(e["norm_p"]); norm_g.cargar(e["norm_g"]); norm_v.cargar(e["norm_v"])
        pasos_tot, it = e["pasos"], e["iter"]
    (a.salida / "config.json").write_text(json.dumps({**vars(a), "salida": str(a.salida),
                                                       "continuar": str(a.continuar) if a.continuar else None,
                                                       "dim_obs_pata": DO, "dim_obs_global": DG}, indent=1))
    registro = (a.salida / "progreso.csv").open("a", newline="")
    campos = ["iter", "pasos", "minutos", "r_paso", "largo_ep", "retorno_ep", "caidas_pct", "kl", "clipfrac",
              "perdida_v", "std", "pasos_s"]
    w = csv.DictWriter(registro, fieldnames=campos)
    if registro.tell() == 0:
        w.writeheader()
    t0 = time.time()
    eps_recientes = []
    T = a.pasos_iter
    while time.time() - t0 < a.minutos * 60 and pasos_tot < a.pasos_max:
        t_it = time.time()
        B_op = torch.zeros(T, N, P, DO); B_og = torch.zeros(T, N, DG); B_a = torch.zeros(T, N, P, DA)
        B_lp = torch.zeros(T, N, P); B_r = torch.zeros(T, N); B_fin = torch.zeros(T, N); B_v = torch.zeros(T, N)
        norm_p.actualizar(op); norm_g.actualizar(og)
        for t in range(T):
            with torch.no_grad():
                dist = actor.distribucion(norm_p(op))
                acc = dist.sample()
                lp = dist.log_prob(acc).sum(-1)
                v = norm_v.desnormalizar(critico(norm_g(og)))
            res = envs.paso(acc.clamp(-1, 1).numpy())
            r = torch.tensor([x[1] for x in res], dtype=torch.float32)
            term = torch.tensor([x[2] for x in res], dtype=torch.float32)
            trunc = torch.tensor([x[3] for x in res], dtype=torch.float32)
            for k, x in enumerate(res):                       # truncado por tiempo: suma γ·V(s_final)
                if x[4] is not None:
                    with torch.no_grad():
                        vf = norm_v.desnormalizar(critico(norm_g(torch.as_tensor(x[4])[None])))[0]
                    r[k] += a.gamma * vf
                if x[5] is not None:
                    eps_recientes.append(x[5])
            B_op[t], B_og[t], B_a[t], B_lp[t], B_r[t], B_v[t] = op, og, acc, lp, r, v
            B_fin[t] = torch.maximum(term, trunc)
            op, og = apilar([x[0] for x in res])
        with torch.no_grad():
            v_ult = norm_v.desnormalizar(critico(norm_g(og)))
        ventaja = torch.zeros(T, N); g = torch.zeros(N)
        for t in reversed(range(T)):
            v_sig = v_ult if t == T - 1 else B_v[t + 1]
            no_fin = 1.0 - B_fin[t]
            delta = B_r[t] + a.gamma * v_sig * no_fin - B_v[t]
            g = delta + a.gamma * a.lam * no_fin * g
            ventaja[t] = g
        retorno = ventaja + B_v
        norm_v.actualizar(retorno)
        # aplanar: cada (t, entorno) es una muestra; las 4 patas van juntas
        f = lambda x: x.reshape(T * N, *x.shape[2:])
        op_f, og_f, a_f, lp_f = f(B_op), f(B_og), f(B_a), f(B_lp)
        adv_f, ret_f = f(ventaja), f(retorno)
        adv_f = (adv_f - adv_f.mean()) / (adv_f.std() + 1e-8)
        op_n, og_n, ret_n = norm_p(op_f), norm_g(og_f), norm_v(ret_f)
        idx_tot = T * N; tam = idx_tot // a.minilotes
        kls, clips, pvs = [], [], []
        for _ in range(a.epocas):
            perm = torch.randperm(idx_tot)
            for m in range(a.minilotes):
                idx = perm[m * tam:(m + 1) * tam]
                dist = actor.distribucion(op_n[idx])
                lp_n = dist.log_prob(a_f[idx]).sum(-1)            # (lote, 4): un cociente por pata
                ratio = (lp_n - lp_f[idx]).exp()
                adv = adv_f[idx][:, None]
                perdida_pi = -torch.min(ratio * adv, ratio.clamp(1 - a.clip, 1 + a.clip) * adv).mean()
                perdida_pi = perdida_pi - a.entropia * dist.entropy().sum(-1).mean()
                opt_a.zero_grad(); perdida_pi.backward()
                torch.nn.utils.clip_grad_norm_(actor.parameters(), 1.0); opt_a.step()
                perdida_v = ((critico(og_n[idx]) - ret_n[idx]) ** 2).mean()
                opt_c.zero_grad(); perdida_v.backward()
                torch.nn.utils.clip_grad_norm_(critico.parameters(), 1.0); opt_c.step()
                with torch.no_grad():
                    kls.append(((ratio - 1) - ratio.log()).mean().item())
                    clips.append(((ratio - 1).abs() > a.clip).float().mean().item())
                    pvs.append(perdida_v.item())
        pasos_tot += T * N; it += 1
        recientes = eps_recientes[-50:]
        fila = dict(iter=it, pasos=pasos_tot, minutos=round((time.time() - t0) / 60, 2),
                    r_paso=round(B_r.mean().item(), 4),
                    largo_ep=round(float(np.mean([e[0] for e in recientes])), 1) if recientes else "",
                    retorno_ep=round(float(np.mean([e[1] for e in recientes])), 1) if recientes else "",
                    caidas_pct=round(100 * float(np.mean([e[2] != "" for e in recientes])), 1) if recientes else "",
                    kl=f"{np.mean(kls):.2e}", clipfrac=round(float(np.mean(clips)), 3), perdida_v=round(float(np.mean(pvs)), 4),
                    std=round(actor.log_std.exp().mean().item(), 3), pasos_s=round(T * N / (time.time() - t_it)))
        w.writerow(fila); registro.flush()
        if it % 10 == 0:
            print(" ".join(f"{k}={v}" for k, v in fila.items()), flush=True)
            torch.save(dict(actor=actor.state_dict(), critico=critico.state_dict(), norm_p=norm_p.estado(),
                            norm_g=norm_g.estado(), norm_v=norm_v.estado(), pasos=pasos_tot, iter=it,
                            candidata=a.candidata, modo=a.modo), a.salida / "politica.pt")
    torch.save(dict(actor=actor.state_dict(), critico=critico.state_dict(), norm_p=norm_p.estado(),
                    norm_g=norm_g.estado(), norm_v=norm_v.estado(), pasos=pasos_tot, iter=it,
                    candidata=a.candidata, modo=a.modo), a.salida / "politica.pt")
    envs.cerrar()
    print(f"fin: {pasos_tot} pasos en {(time.time() - t0) / 60:.1f} min → {a.salida}")


if __name__ == "__main__":
    main()
