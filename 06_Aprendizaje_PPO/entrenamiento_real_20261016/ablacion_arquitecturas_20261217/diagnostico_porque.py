#!/usr/bin/env python3
"""Ablación de arquitecturas (17-dic-2026): ¿por qué unas redes aprenden y otras no?

Dos mediciones por cada red entrenada (marcha × arquitectura × semilla):

1. Dinámica del entrenamiento, de progress.csv de SB3: KL aproximada entre actualizaciones (cuánto cambia de verdad
   el actor), error del crítico (value_loss), varianza explicada y desviación de la gaussiana del actor.
   → graficas/dinamica_<marcha>.png y dinamica_entrenamiento.csv

2. Autopsia de la red en tres momentos (al nacer, a los 100 000 pasos y al final). Se juega un lote de 2048 pasos
   con la red, igual que en el entrenamiento, y se calcula con ese lote lo mismo que calcula PPO en una actualización:
     · norma del gradiente del actor (pérdida de la política) y del crítico (0,5 × error cuadrático del valor);
     · el recorte global de SB3 (max_grad_norm = 0,5) divide los DOS por la norma total: si el crítico es enorme,
       el gradiente del actor queda casi en cero; con Adam (eps = 1e-8), los gradientes por debajo de ~1e-8 casi no
       mueven los pesos. «factor_adam» = mediana de |g|/(|g|+1e-8) en los pesos del actor (1 = paso normal, 0 = nada);
     · saturación de las neuronas tanh (|h| > 0,97: la derivada es < 0,06 y casi no pasa gradiente) y neuronas ReLU
       muertas (nunca se activan en todo el lote: su gradiente es exactamente 0);
     · tamaño de la acción media del actor (antes del recorte a ±1 → ±0,08 rad).
   → diagnostico_red.csv

Uso: diagnostico_porque.py [--marchas galope trote carrera] [--procesos 4]
En carrera se analiza la etapa 1 (carrera_etapa1_*), que es donde la red aprende la marcha.
"""
import argparse
import csv
import json
import sys
from multiprocessing import Pool
from pathlib import Path

import numpy as np

AQUI = Path(__file__).resolve().parent
RAIZ = AQUI.parent
sys.path.insert(0, str(RAIZ))
ARQS = ["base", "a1", "a3", "a4", "a5"]
SEMILLAS = [9900, 9901, 9902]
COLOR = {"base": "#257de0", "a1": "#f47230", "a3": "#00b894", "a4": "#f2a600", "a5": "#ee7fac"}
NOMBRE = {"base": "base 64t-64t", "a1": "a1 128t-64t-32t", "a3": "a3 64r-64r",
          "a4": "a4 128r-64t", "a5": "a5 128r-64r-32t"}
ACTUADOR = {"galope": "actuadores_galope_articulacion.json", "trote": "actuadores_trote_articulacion.json",
            "carrera": "actuadores_ciclo2.json"}


def carpeta(marcha, arq):
    return AQUI / (f"carrera_etapa1_{arq}" if marcha == "carrera" else f"{marcha}_{arq}")


# ── 2. Autopsia de la red ────────────────────────────────────────────────────────────────────────────────────────
def preparar_entorno(meta, ruta_act, semilla):
    import entrenar_ppo_real as E
    m = meta["marcha"]
    E.MARCHA = m["tipo"]
    E.PASO_CICLO_S, E.TROTE_CICLO_S = m.get("ciclo_paso_s", 2.4), m.get("ciclo_trote_s", 1.0)
    E.FEMUR_AMP_DEG, E.TIBIA_AMP_DEG, E.FASE_MOV_S = m["femur_deg"], m["tibia_deg"], m.get("fase_s", 0.5)
    E.APERTURA_DEG, E.COXA_AMP_DEG = m.get("apertura_deg", 0.0), m.get("coxa_deg", 0.0)
    E.SENSADAS, E.SIN_RESIDUAL = E.SENSADAS_COMPLETO, E.SIN_RESIDUAL_COMPLETO
    E.ALEATORIZAR = True
    E.NovaRealEnv.pesos = dict(meta["pesos"])
    E.RUTA_TERMINOS = None
    actuador = json.loads(Path(ruta_act).read_text())
    return E.NovaRealEnv(actuador, seed=semilla, control_dt=meta["control_dt"],
                         episode_cycles=meta["ciclos_episodio"])


def autopsia(trabajo):
    import torch
    import torch.nn.functional as F
    torch.set_num_threads(1)
    from stable_baselines3 import PPO
    from arquitecturas import PoliticaArquitectura
    marcha, arq, semilla, momento = trabajo
    sdir = carpeta(marcha, arq) / f"semilla_{semilla}"
    meta = json.loads((sdir / "metadata.json").read_text())
    env = preparar_entorno(meta, RAIZ / ACTUADOR[marcha], 4242)
    if momento == "inicial":
        modelo = PPO(PoliticaArquitectura, env, seed=semilla, n_steps=2048, batch_size=256, learning_rate=1e-4,
                     policy_kwargs=dict(arquitectura=arq), device="cpu")
    else:
        ruta = sdir / ("policy.zip" if momento == "final" else "intermedias/policy_100000_steps.zip")
        modelo = PPO.load(ruta, device="cpu")
    pol = modelo.policy
    pol.set_training_mode(False)
    torch.manual_seed(semilla)

    # Lote de 2048 pasos con acciones muestreadas (como en el entrenamiento).
    N, gamma, lam = 2048, 0.99, 0.95
    obs_l, act_l, rew_l, fin_l, val_l = [], [], [], [], []
    obs, _ = env.reset(seed=4242)
    ep = 0
    for _ in range(N):
        with torch.no_grad():
            t = torch.as_tensor(obs[None], dtype=torch.float32)
            dist = pol.get_distribution(t)
            a = dist.sample()[0].numpy()
            v = pol.predict_values(t)[0, 0].item()
        nobs, r, term, trunc, _ = env.step(a)
        obs_l.append(obs); act_l.append(a); rew_l.append(r); val_l.append(v); fin_l.append(term or trunc)
        obs = nobs
        if term or trunc:
            ep += 1
            obs, _ = env.reset(seed=4242 + ep)
    with torch.no_grad():
        v_ult = pol.predict_values(torch.as_tensor(obs[None], dtype=torch.float32))[0, 0].item()
    rew, val, fin = np.array(rew_l), np.array(val_l), np.array(fin_l)
    adv = np.zeros(N); g = 0.0
    for i in reversed(range(N)):
        v_sig = v_ult if i == N - 1 else val[i + 1]
        no_fin = 0.0 if fin[i] else 1.0
        delta = rew[i] + gamma * v_sig * no_fin - val[i]
        g = delta + gamma * lam * no_fin * g
        adv[i] = g
    ret = adv + val
    O = torch.as_tensor(np.array(obs_l), dtype=torch.float32)
    A = torch.as_tensor(np.array(act_l), dtype=torch.float32)
    ADV, RET = torch.as_tensor(adv, dtype=torch.float32), torch.as_tensor(ret, dtype=torch.float32)

    actor = [p for n, p in pol.named_parameters() if n.startswith(("mlp_extractor.policy_net", "action_net", "log_std"))]
    critico = [p for n, p in pol.named_parameters() if n.startswith(("mlp_extractor.value_net", "value_net"))]
    n_pi, n_v, recorte, factor, ef = [], [], [], [], []
    for k in range(0, N, 256):                                   # minilotes de 256, como batch_size
        o, a_, ad, re = O[k:k + 256], A[k:k + 256], ADV[k:k + 256], RET[k:k + 256]
        ad = (ad - ad.mean()) / (ad.std() + 1e-8)
        pol.zero_grad()
        logp = pol.get_distribution(o).log_prob(a_)
        (-(ad * logp).mean()).backward()                        # gradiente de la pérdida de PPO con ratio = 1
        gpi = torch.cat([p.grad.flatten() for p in actor if p.grad is not None])
        pol.zero_grad()
        (0.5 * F.mse_loss(re, pol.predict_values(o).flatten())).backward()   # vf_coef = 0,5
        gv = torch.cat([p.grad.flatten() for p in critico if p.grad is not None])
        npi, nv = gpi.norm().item(), gv.norm().item()
        c = min(1.0, 0.5 / max(np.hypot(npi, nv), 1e-12))     # recorte global max_grad_norm = 0,5
        ga = (c * gpi).abs()
        n_pi.append(npi); n_v.append(nv); recorte.append(c)
        ef.append(ga.median().item()); factor.append((ga / (ga + 1e-8)).median().item())

    # Activaciones de cada capa oculta con todas las observaciones del lote.
    fila = dict(marcha=marcha, arquitectura=arq, semilla=semilla, momento=momento,
                norma_grad_actor=np.median(n_pi), norma_grad_critico=np.median(n_v),
                recorte=np.median(recorte), grad_actor_efectivo=np.median(ef), factor_adam=np.median(factor),
                error_critico_rms=float(np.sqrt(np.mean((ret - val) ** 2))), retorno_rms=float(np.sqrt(np.mean(ret ** 2))),
                episodios=ep, pasos_por_episodio=round(N / max(ep, 1), 1))
    with torch.no_grad():
        for red, nombre in ((pol.mlp_extractor.policy_net, "actor"), (pol.mlp_extractor.value_net, "critico")):
            h = O
            for i, capa in enumerate(red):
                h = capa(h)
                if isinstance(capa, torch.nn.Tanh):
                    fila[f"{nombre}_c{i // 2 + 1}"] = f"tanh sat {100 * (h.abs() > 0.97).float().mean().item():.0f}%"
                elif isinstance(capa, torch.nn.ReLU):
                    muertas = (h.max(0).values <= 0).float().mean().item()
                    fila[f"{nombre}_c{i // 2 + 1}"] = (f"relu muertas {100 * muertas:.0f}% "
                                                       f"ceros {100 * (h <= 0).float().mean().item():.0f}%")
        media = pol.action_net(pol.mlp_extractor.forward_actor(O)).numpy()
        fila["accion_media_abs"] = float(np.abs(media).mean())
        fila["accion_saturada_pct"] = float(100 * (np.abs(media) > 1).mean())
        fila["std_actor"] = float(torch.exp(pol.log_std).mean().item())
    return fila


# ── 1. Dinámica del entrenamiento ────────────────────────────────────────────────────────────────────────────────
def dinamica(marchas):
    import matplotlib
    matplotlib.use("Agg")
    import matplotlib.pyplot as plt
    import pandas as pd
    filas = []
    (AQUI / "graficas").mkdir(exist_ok=True)
    paneles = [("train/approx_kl", "KL aproximada por actualización\n(cuánto cambia el actor)", "log"),
               ("train/value_loss", "Error del crítico (value_loss)", "log"),
               ("train/explained_variance", "Varianza explicada por el crítico", "linear"),
               ("train/std", "Desviación de la gaussiana del actor", "linear")]
    for marcha in marchas:
        fig, ejes = plt.subplots(2, 2, figsize=(11, 7.5), constrained_layout=True)
        for arq in ARQS:
            curvas = {}
            for s in SEMILLAS:
                p = carpeta(marcha, arq) / f"semilla_{s}" / "progress.csv"
                if not p.exists() or not (p.parent / "policy.zip").exists():
                    continue
                d = pd.read_csv(p).dropna(subset=["train/approx_kl"])
                curvas[s] = d
                n = len(d)
                filas.append(dict(marcha=marcha, arquitectura=arq, semilla=s,
                                  kl_mediana=d["train/approx_kl"].median(),
                                  kl_ultimo_20=d["train/approx_kl"].iloc[int(.8 * n):].median(),
                                  value_loss_mediana=d["train/value_loss"].median(),
                                  value_loss_final=d["train/value_loss"].iloc[int(.8 * n):].median(),
                                  var_explicada_final=d["train/explained_variance"].iloc[int(.8 * n):].median(),
                                  std_final=d["train/std"].iloc[-1],
                                  clip_fraction_mediana=d["train/clip_fraction"].median()))
            if not curvas:
                continue
            for eje, (col, titulo, escala) in zip(ejes.flat, paneles):
                x = None
                ys = []
                for d in curvas.values():
                    y = d[col].rolling(25, min_periods=1).median().to_numpy()
                    xx = d["time/total_timesteps"].to_numpy() / 1e6
                    if x is None or len(xx) < len(x):
                        x = xx
                    ys.append(y)
                ys = np.array([y[:len(x)] for y in ys])
                if escala == "log":
                    ys = np.clip(ys, 1e-12, None)
                    centro = np.exp(np.log(ys).mean(0))
                else:
                    centro = ys.mean(0)
                eje.plot(x, centro, color=COLOR[arq], lw=2, label=NOMBRE[arq])
                eje.fill_between(x, ys.min(0), ys.max(0), color=COLOR[arq], alpha=.15, lw=0)
                eje.set_yscale(escala)
                eje.set_title(titulo, fontsize=10)
                eje.set_xlabel("millones de pasos")
                eje.grid(alpha=.25)
        h, l = ejes.flat[0].get_legend_handles_labels()
        fig.legend(h, l, loc="lower center", ncol=5, bbox_to_anchor=(.5, -.06), frameon=False)
        etapa = " (etapa 1)" if marcha == "carrera" else ""
        fig.suptitle(f"{marcha.capitalize()}{etapa}: dinámica interna de PPO por arquitectura "
                     "(media de 3 semillas, banda = mín–máx)", fontsize=12)
        fig.savefig(AQUI / "graficas" / f"dinamica_{marcha}.png", dpi=130, bbox_inches="tight")
        plt.close(fig)
    if filas:
        with (AQUI / "dinamica_entrenamiento.csv").open("w", newline="") as f:
            w = csv.DictWriter(f, fieldnames=list(filas[0])); w.writeheader(); w.writerows(filas)
    return filas


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--marchas", nargs="+", default=["galope", "trote", "carrera"])
    ap.add_argument("--procesos", type=int, default=4)
    a = ap.parse_args()
    dinamica(a.marchas)
    trabajos = [(m, q, s, t) for m in a.marchas for q in ARQS for s in SEMILLAS
                for t in ("inicial", "100k", "final")
                if (carpeta(m, q) / f"semilla_{s}" / "policy.zip").exists()]
    salida = AQUI / "diagnostico_red.csv"
    previas = list(csv.DictReader(salida.open())) if salida.exists() else []
    hechas = {(f["marcha"], f["arquitectura"], f["semilla"], f["momento"]) for f in previas}
    trabajos = [t for t in trabajos if (t[0], t[1], str(t[2]), t[3]) not in hechas]
    with Pool(a.procesos) as pool:
        nuevas = pool.map(autopsia, trabajos)
    filas = previas + nuevas
    campos = []
    for f in filas:
        campos += [k for k in f if k not in campos]
    with salida.open("w", newline="") as fh:
        w = csv.DictWriter(fh, fieldnames=campos); w.writeheader(); w.writerows(filas)
    print(f"{len(nuevas)} autopsias nuevas → {salida.name}")


if __name__ == "__main__":
    main()
