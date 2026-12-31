#!/usr/bin/env python3
"""Entrenamiento MAPPO de la locomoción del Nova (fase 2): un agente por pata, crítico central.

  · 11 procesos × 4 entornos (44 en total) con `entornos_paralelos.py`: cada proceso avanza varios entornos y
    cada proceso ejecuta su copia del actor y devuelve la trayectoria entera; el crítico y la actualización corren
    en el proceso principal con PyTorch en la CPU.
  · MAPPO (Yu et al., 2022): las 4 patas comparten el actor y la recompensa común; la ventaja (GAE) se calcula con el
    crítico central y es la misma para las 4 patas; cada pata tiene su propio cociente de probabilidades.
  · Actor y crítico con optimizadores y recortes de gradiente SEPARADOS: el error del crítico no le quita gradiente
    al actor. Valor normalizado (media y desviación móviles de los retornos).
  · Al truncar por tiempo se suma γ·V(s_final): "se acabó el tiempo" no se confunde con "se cayó".
  · Estabilidad (27-dic, la semilla 1 se desestabilizó al final): σ mínima de la acción (--std-min), tasa de
    aprendizaje que baja lineal hasta --lr-final, parada temprana de las épocas si la KL pasa de 1,5 × --kl-objetivo,
    y se guarda también la **mejor** política (politica_mejor.pt, mayor retorno medio de los últimos 100 episodios).
  · Registro por iteración (progreso.csv): recompensa por paso, duración de episodios, KL del actor, pérdidas,
    desviación de la acción, pasos/s. Si la KL queda < 1e-6 o la duración de los episodios baja, algo está mal.

Uso:
  .venv-mujoco/bin/python 12_Proyecto_Multiagente/codigo/mappo/entrenar.py --salida corridas/prueba \
      --modo residuo --minutos 10 [--procesos 11 --entornos 4] [--candidata B] [--semilla 1]
"""
from __future__ import annotations

import argparse
import csv
import json
import sys
import time
from pathlib import Path

import numpy as np
import torch

CODIGO = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(CODIGO / "entornos")); sys.path.insert(0, str(CODIGO / "mappo"))
from entornos_paralelos import EntornosParalelos  # noqa: E402
from redes import CANDIDATAS, ActorPata, CriticoCentral, Normalizador  # noqa: E402


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--salida", type=Path, required=True)
    ap.add_argument("--modo", choices=("residuo", "absoluto"), default="residuo")
    ap.add_argument("--candidata", choices=tuple(CANDIDATAS), default="B")
    ap.add_argument("--semilla", type=int, default=1)
    ap.add_argument("--procesos", type=int, default=11, help="procesos de simulación (deja un hilo para la red)")
    ap.add_argument("--entornos", type=int, default=4, help="entornos por proceso")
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
    ap.add_argument("--std-min", type=float, default=0.1,
                    help="σ mínima de la acción (la semilla 1 del 27-dic colapsó a 0,07 y se desestabilizó)")
    ap.add_argument("--kl-objetivo", type=float, default=0.02,
                    help="se cortan las épocas de la iteración si la KL pasa de 1,5 × este valor (0 = sin corte)")
    ap.add_argument("--lr-final", type=float, default=0.1,
                    help="fracción de la tasa de aprendizaje al final (baja lineal según tiempo o pasos)")
    ap.add_argument("--hilos-actualizacion", type=int, default=3,
                    help="hilos de PyTorch al actualizar (los procesos de simulación están quietos en ese momento)")
    ap.add_argument("--continuar", type=Path, help="parte de esta politica.pt (actor, crítico y normalizadores)")
    ap.add_argument("--terreno", type=float, default=0.0,
                    help="desnivel máximo del terreno irregular (m); cada episodio sortea entre 0 y este valor")
    ap.add_argument("--std-inicial", type=float, default=0.0,
                    help="al continuar, fija la σ de la acción en este valor para volver a explorar (0 = la que traía)")
    a = ap.parse_args()
    torch.manual_seed(a.semilla); np.random.seed(a.semilla)
    torch.set_num_threads(1)
    a.salida.mkdir(parents=True, exist_ok=True)
    cfg = dict(modo_accion=a.modo, terreno_max=a.terreno)
    envs = EntornosParalelos(a.procesos, a.entornos, a.semilla, cfg, CANDIDATAS[a.candidata])
    op, og = (torch.as_tensor(x) for x in envs.obs_inicial())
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
        if a.std_inicial > 0:
            with torch.no_grad():
                actor.log_std.fill_(float(np.log(a.std_inicial)))
    (a.salida / "config.json").write_text(json.dumps({**vars(a), "salida": str(a.salida),
                                                       "continuar": str(a.continuar) if a.continuar else None,
                                                       "dim_obs_pata": DO, "dim_obs_global": DG}, indent=1))
    registro = (a.salida / "progreso.csv").open("a", newline="")
    campos = ["iter", "pasos", "minutos", "r_paso", "largo_ep", "retorno_ep", "caidas_pct", "kl", "clipfrac",
              "perdida_v", "std", "lr_factor", "minilotes_hechos", "pasos_s", "s_recoleccion", "s_actualizacion"]
    w = csv.DictWriter(registro, fieldnames=campos)
    if registro.tell() == 0:
        w.writeheader()
    t0 = time.time()
    eps_recientes = []
    T = a.pasos_iter
    def guardar(nombre: str, **extra):
        torch.save(dict(actor=actor.state_dict(), critico=critico.state_dict(), norm_p=norm_p.estado(),
                        norm_g=norm_g.estado(), norm_v=norm_v.estado(), pasos=pasos_tot, iter=it,
                        candidata=a.candidata, modo=a.modo, **extra), a.salida / nombre)

    log_std_min = float(np.log(a.std_min))
    pasos_ini = pasos_tot
    mejor = -np.inf
    while time.time() - t0 < a.minutos * 60 and pasos_tot < a.pasos_max:
        t_it = time.time()
        avance = min(1.0, max((t_it - t0) / (a.minutos * 60), (pasos_tot - pasos_ini) / max(1.0, a.pasos_max - pasos_ini)))
        factor_lr = 1.0 - (1.0 - a.lr_final) * avance
        for g_, lr0 in ((opt_a, a.lr_actor), (opt_c, a.lr_critico)):
            for grupo in g_.param_groups:
                grupo["lr"] = lr0 * factor_lr
        norm_p.actualizar(op); norm_g.actualizar(og)
        (B_op, B_og, B_a, B_lp, B_r, TE_, TR_, finales, eps, (P_, G_)) = envs.recolectar(
            actor.state_dict(), norm_p.media, norm_p.var, T)
        B_op, B_og, B_a, B_lp, B_r = (torch.as_tensor(x) for x in (B_op, B_og, B_a, B_lp, B_r))
        B_fin = torch.as_tensor(TE_ | TR_).float()
        eps_recientes.extend(eps)
        with torch.no_grad():                                  # crítico en un solo lote (no cambió al recolectar)
            B_v = norm_v.desnormalizar(critico(norm_g(B_og)))
            if finales:                                        # truncado por tiempo: suma γ·V(s_final)
                tt, nn_ = [f[0] for f in finales], [f[1] for f in finales]
                gf = torch.as_tensor(np.stack([f[2] for f in finales]))
                B_r[tt, nn_] += a.gamma * norm_v.desnormalizar(critico(norm_g(gf)))
        op, og = torch.as_tensor(P_), torch.as_tensor(G_)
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
        t_act = time.time()
        torch.set_num_threads(a.hilos_actualizacion)
        norm_v.actualizar(retorno)
        # aplanar: cada (t, entorno) es una muestra; las 4 patas van juntas
        f = lambda x: x.reshape(T * N, *x.shape[2:])
        op_f, og_f, a_f, lp_f = f(B_op), f(B_og), f(B_a), f(B_lp)
        adv_f, ret_f = f(ventaja), f(retorno)
        adv_f = (adv_f - adv_f.mean()) / (adv_f.std() + 1e-8)
        op_n, og_n, ret_n = norm_p(op_f), norm_g(og_f), norm_v(ret_f)
        idx_tot = T * N; tam = idx_tot // a.minilotes
        kls, clips, pvs = [], [], []
        cortado = False
        for _ in range(a.epocas):
            if cortado:
                break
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
                with torch.no_grad():
                    actor.log_std.clamp_(min=log_std_min)
                perdida_v = ((critico(og_n[idx]) - ret_n[idx]) ** 2).mean()
                opt_c.zero_grad(); perdida_v.backward()
                torch.nn.utils.clip_grad_norm_(critico.parameters(), 1.0); opt_c.step()
                with torch.no_grad():
                    kls.append(((ratio - 1) - ratio.log()).mean().item())
                    clips.append(((ratio - 1).abs() > a.clip).float().mean().item())
                    pvs.append(perdida_v.item())
                if a.kl_objetivo > 0 and kls[-1] > 1.5 * a.kl_objetivo:   # parada temprana por KL
                    cortado = True
                    break
        torch.set_num_threads(1)
        pasos_tot += T * N; it += 1
        recientes = eps_recientes[-50:]
        fila = dict(iter=it, pasos=pasos_tot, minutos=round((time.time() - t0) / 60, 2),
                    r_paso=round(B_r.mean().item(), 4),
                    largo_ep=round(float(np.mean([e[0] for e in recientes])), 1) if recientes else "",
                    retorno_ep=round(float(np.mean([e[1] for e in recientes])), 1) if recientes else "",
                    caidas_pct=round(100 * float(np.mean([e[2] != "" for e in recientes])), 1) if recientes else "",
                    kl=f"{np.mean(kls):.2e}", clipfrac=round(float(np.mean(clips)), 3), perdida_v=round(float(np.mean(pvs)), 4),
                    std=round(actor.log_std.exp().mean().item(), 3),
                    lr_factor=round(factor_lr, 3), minilotes_hechos=len(kls), pasos_s=round(T * N / (time.time() - t_it)),
                    s_recoleccion=round(t_act - t_it, 3), s_actualizacion=round(time.time() - t_act, 3))
        w.writerow(fila); registro.flush()
        if it % 10 == 0:
            print(" ".join(f"{k}={v}" for k, v in fila.items()), flush=True)
            guardar("politica.pt")
            ultimos = eps_recientes[-100:]
            if len(ultimos) == 100:                   # mejor política: mayor retorno medio (las caídas lo bajan)
                valor = float(np.mean([e[1] for e in ultimos]))
                if valor > mejor:
                    mejor = valor
                    guardar("politica_mejor.pt", retorno_100=valor)
    guardar("politica.pt")
    envs.cerrar()
    print(f"fin: {pasos_tot} pasos en {(time.time() - t0) / 60:.1f} min → {a.salida}")


if __name__ == "__main__":
    main()
