#!/usr/bin/env python3
"""Entrenamiento PPO del gateo en cámara lenta, para ver y grabar cómo aprende (8-dic-2026).

Es el mismo entorno, la misma recompensa y el mismo PPO que entrenar_ppo_real.py (configuración de
ppo_v31_gateo), pero muy lento y mostrando en consola, paso a paso, lo que hace el computador:

  1. Lo que lee el simulador: los 8 sensores (ángulos), la fase de la marcha y la corrección previa = 22 números.
  2. El ACTOR (22→64→64→12): cuánto suma cada neurona para dar la corrección y el ruido de exploración.
  3. El CRÍTICO (22→64→64→1): cuánto premio futuro espera desde esa situación.
  4. El estado del cuerpo (altura, inclinación y avance), que solo usa la recompensa.
  5. La RECOMPENSA de ese paso, término por término, con la fórmula y los números reales.
Cuando junta n_steps pasos («práctica») se detiene y muestra cómo APRENDE: la ventaja de cada paso
(r + γ·V(s') − V(s)), las pérdidas en cada pasada y cómo cambian la probabilidad de las acciones, el crítico y los pesos.

Por defecto el robot parte con una red nueva (sin aprender). La marcha base sostiene el gateo aunque el actor
se equivoque; para ver caídas se le dan empujones laterales (--empujon 20). Es solo una demostración:
no guarda políticas ni toca el robot.

Ejemplos:
  python entrenar_en_vivo.py                       # gateo, ventana del robot + panel en consola
  python entrenar_en_vivo.py --empujon 20          # con empujones, para ver caídas y castigos
  python entrenar_en_vivo.py --pausa 0.6 --cada 1  # aún más lento
  python entrenar_en_vivo.py --politica ppo_v31_gateo/semilla_4009/policy.zip   # parte de la política entrenada
"""

from __future__ import annotations

import argparse
import json
import os
import subprocess
import sys
import time
from pathlib import Path

import gymnasium as gym
import mujoco
import numpy as np
import torch

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
import entrenar_ppo_real as E  # noqa: E402
from stable_baselines3 import PPO  # noqa: E402
from stable_baselines3.common.callbacks import BaseCallback  # noqa: E402

# Colores ANSI para la consola.
VERDE, ROJO, AZUL, AMARILLO, GRIS, NEGRITA, FIN = ("\033[92m", "\033[91m", "\033[94m", "\033[93m", "\033[90m",
                                                    "\033[1m", "\033[0m")
PATA = {"front_left": "FL", "front_right": "FR", "rear_left": "RL", "rear_right": "RR"}


def corto(nombre):
    """front_left_femur_joint -> fémur FL."""
    for k, v in PATA.items():
        if nombre.startswith(k):
            parte = nombre[len(k) + 1:].replace("_joint", "")
            return {"femur": "fémur", "tibia": "tibia", "coxa": "coxa"}[parte] + " " + v
    return nombre


def color(v, fmt="+.4f"):
    s = format(v, fmt)
    return (VERDE if v > 0 else ROJO if v < 0 else GRIS) + s + FIN


def barra(v, escala, ancho=20):
    """Barra centrada: a la izquierda en rojo si es negativo, a la derecha en verde si es positivo."""
    n = int(min(ancho, round(abs(v) / escala * ancho)))
    if v >= 0:
        return " " * ancho + "│" + VERDE + "█" * n + FIN + " " * (ancho - n)
    return " " * (ancho - n) + ROJO + "█" * n + FIN + "│" + " " * ancho


def mostrar(lineas):
    """Redibuja el panel en el mismo lugar de la terminal (sin desplazarla)."""
    sys.stdout.write("\033[H" + "\n".join(l + "\033[K" for l in lineas) + "\n\033[J")
    sys.stdout.flush()


# ----------------------------------------------------------------------------------------------------------
# Entorno: el de entrenar_ppo_real.py con la configuración guardada en metadata.json.
# ----------------------------------------------------------------------------------------------------------
def crear_entorno(carpeta, ciclos, semilla):
    md = json.loads((carpeta / "metadata.json").read_text())
    m = md["marcha"]
    E.MARCHA = m["tipo"]
    E.FEMUR_AMP_DEG, E.TIBIA_AMP_DEG, E.FASE_MOV_S = m["femur_deg"], m["tibia_deg"], m.get("fase_s", 0.5)
    E.PASO_CICLO_S, E.TROTE_CICLO_S = m.get("ciclo_paso_s", 2.0), m.get("ciclo_trote_s", 1.0)
    E.APERTURA_DEG, E.COXA_AMP_DEG = m.get("apertura_deg", 0.0), m.get("coxa_deg", 0.0)
    if len(md["observacion"]) > 5:
        E.SENSADAS, E.SIN_RESIDUAL = E.SENSADAS_COMPLETO, E.SIN_RESIDUAL_COMPLETO
    E.ALEATORIZAR = bool(md.get("aleatorizar_actuador", False))
    E.NovaRealEnv.pesos = md.get("pesos", {})
    # Con RUTA_TERMINOS el entorno guarda en env._t cada término de la recompensa (no cambia la recompensa).
    E.RUTA_TERMINOS = Path(os.environ.get("TMPDIR", "/tmp")) / "terminos_en_vivo.csv"
    dt = md.get("control_dt", 0.03)
    env = E.NovaRealEnv(md["actuador"], seed=semilla, control_dt=dt, episode_cycles=ciclos)
    return env, md, dt


class Ventana:
    """Dibuja el robot fuera de pantalla y lo manda a ffplay (la vía que funciona en este PC)."""

    def __init__(self, env, titulo, ancho=960, alto=600):
        self.env = env
        env.model.vis.global_.offwidth = max(env.model.vis.global_.offwidth, ancho)
        env.model.vis.global_.offheight = max(env.model.vis.global_.offheight, alto)
        self.r = mujoco.Renderer(env.model, alto, ancho)
        self.cam = mujoco.MjvCamera()
        self.cam.distance, self.cam.azimuth, self.cam.elevation = 0.9, 135.0, -18.0
        self.base = env.base_body
        entorno = dict(os.environ)
        entorno["SDL_AUDIODRIVER"] = "dummy"
        cmd = ["ffplay", "-loglevel", "error", "-fflags", "nobuffer", "-probesize", "32", "-analyzeduration", "0",
               "-window_title", titulo, "-f", "rawvideo", "-pixel_format", "rgb24",
               "-video_size", f"{ancho}x{alto}", "-framerate", "60", "-i", "-"]
        self.p = subprocess.Popen(cmd, stdin=subprocess.PIPE, env=entorno)
        self.abierta = True

    def cuadro(self):
        if not self.abierta:
            return
        self.cam.lookat[:] = self.env.data.xpos[self.base]
        self.r.update_scene(self.env.data, camera=self.cam)
        try:
            self.p.stdin.write(self.r.render().tobytes())
            self.p.stdin.flush()
        except BrokenPipeError:
            self.abierta = False

    def cerrar(self):
        try:
            self.p.stdin.close()
        except BrokenPipeError:
            pass
        self.p.wait()


class EnVivo(gym.Wrapper):
    """Aplica los empujones, mide el cuerpo antes y después de cada paso y dibuja la ventana."""

    def __init__(self, env, ventana, empujon_n, cada_s):
        super().__init__(env)
        self.ventana, self.empujon_n = ventana, empujon_n
        self.cada = max(1, round(cada_s / env.unwrapped.control_dt))
        self.dur = max(1, round(0.18 / env.unwrapped.control_dt))
        self.antes = {}
        self.episodio, self.paso_ep, self.retorno_ep = 0, 0, 0.0
        self.historial = []                       # retornos de episodios terminados

    def reset(self, **kw):
        obs, info = self.env.reset(**kw)
        self.paso_ep, self.retorno_ep = 0, 0.0
        # No se dibuja aquí: así la ventana sigue mostrando la caída mientras el panel la explica.
        return obs, info

    def step(self, action):
        u = self.env.unwrapped
        b = u.base_body
        self.antes = dict(x=float(u.data.xpos[b, 0]))
        u.data.xfrc_applied[b, :3] = 0.0
        self.fuerza = 0.0
        k = self.paso_ep - u.ramp_steps
        if self.empujon_n and k >= self.cada and k % self.cada < self.dur:
            self.fuerza = self.empujon_n * (1 if (k // self.cada) % 2 else -1)
            u.data.xfrc_applied[b, 1] = self.fuerza
        obs, r, term, trunc, info = self.env.step(action)
        u.data.xfrc_applied[b, :3] = 0.0
        info["dx"] = info["x"] - self.antes["x"]
        info["lat"] = info["y"] - u.initial_y
        info["fuerza"] = self.fuerza
        info["terminos"] = dict(getattr(u, "_t", {}))
        self.paso_ep += 1
        self.retorno_ep += r
        info["paso_ep"], info["retorno_ep"], info["episodio"] = self.paso_ep, self.retorno_ep, self.episodio
        if self.ventana:
            self.ventana.cuadro()
        if term or trunc:
            self.historial.append(self.retorno_ep)
            self.episodio += 1
        return obs, r, term, trunc, info


# ----------------------------------------------------------------------------------------------------------
# Panel de cada paso.
# ----------------------------------------------------------------------------------------------------------
def suma_neurona(pesos, bias, entradas, nombres, n=3):
    """Devuelve 'b + Σ w·x' con las contribuciones más grandes: así suma (o resta) una neurona."""
    contrib = pesos * entradas
    orden = np.argsort(-np.abs(contrib))[:n]
    partes = [f"{w:+.2f}·{nombres[i]}({x:+.2f})" for i, w, x in
              ((i, pesos[i], entradas[i]) for i in orden)]
    resto = float(contrib.sum() - contrib[orden].sum())
    return partes, resto, float(bias), float(contrib.sum() + bias)


class Panel(BaseCallback):
    def __init__(self, envivo, pausa, cada, pausa_caida):
        super().__init__()
        self.ev, self.pausa, self.cada, self.pausa_caida = envivo, pausa, cada, pausa_caida
        self.practica = 1

    def _on_rollout_start(self):
        self.t_practica = 0

    def _on_step(self):
        t0 = time.time()
        L = self.locals
        pol = self.model.policy
        obs = L["obs_tensor"][0].cpu().numpy() if isinstance(L["obs_tensor"], torch.Tensor) else L["obs_tensor"][0]
        accion = L["actions"][0]
        valor = float(L["values"][0])
        r = float(L["rewards"][0])
        info = L["infos"][0]
        term = bool(L["dones"][0]) and not info.get("TimeLimit.truncated", False)
        self.t_practica += 1
        u = self.ev.env.unwrapped
        nombres_obs = [corto(j) for j in E.SENSADAS] + ["sin fase", "cos fase"] + \
                      [f"corr.{corto(j)}" for j in E.JOINTS]

        with torch.no_grad():
            x = torch.as_tensor(obs[None], dtype=torch.float32)
            pn, an = pol.mlp_extractor.policy_net, pol.action_net
            h1 = pn[1](pn[0](x))
            h2 = pn[3](pn[2](h1))
            media = an(h2)[0].numpy()
            sigma = torch.exp(pol.log_std).numpy()
        if not (self.t_practica % self.cada == 0 or term):
            time.sleep(max(0.0, self.pausa - (time.time() - t0)))
            return True

        n = self.model.n_steps
        lin = []
        lin.append(f"{NEGRITA}ENTRENAMIENTO PPO EN VIVO · gateo · práctica {self.practica} · paso {self.t_practica}/{n}"
                   f" · episodio {info['episodio'] + 1}"
                   f" · t = {info['paso_ep'] * u.control_dt:5.2f} s{FIN}")
        llenado = int(30 * self.t_practica / n)
        lin.append(f"{GRIS}memoria de la práctica [{'#' * llenado}{'.' * (30 - llenado)}]  al llenarse, la red aprende"
                   f"{'  ·  RAMPA: se pone de pie' if info['ramp_active'] else ''}{FIN}")
        if info["fuerza"]:
            lin.append(f"{AMARILLO}{NEGRITA}  ⇢ EMPUJÓN LATERAL de {info['fuerza']:+.0f} N{FIN}")
        else:
            lin.append("")

        # 1. Entradas
        lin.append(f"{AZUL}{NEGRITA}1) LO QUE LEE EL SIMULADOR = ENTRADAS DE LAS DOS REDES ({len(obs)} números){FIN}")
        ns = len(E.SENSADAS)
        celdas = [f"{corto(j):>9}: {np.degrees(obs[i]):+6.2f}°" for i, j in enumerate(E.SENSADAS)]
        for i in range(0, ns, 4):
            lin.append("   " + "   ".join(celdas[i:i + 4]))
        fase = np.arctan2(obs[ns], obs[ns + 1]) / (2 * np.pi) % 1
        lin.append(f"   {GRIS}(ángulo del sensor respecto a la postura de pie, con ruido de 1°){FIN}"
                   f"   fase de la marcha: {fase:4.2f} → sin={obs[ns]:+.2f} cos={obs[ns + 1]:+.2f}")
        lin.append(f"   corrección previa ×12 (÷4,6°): " + " ".join(f"{v:+.2f}" for v in obs[ns + 2:]))

        # 2. Actor
        lin.append(f"{AZUL}{NEGRITA}2) ACTOR 22→64→64→12: decide la corrección de cada servo{FIN}")
        k = int(np.argmax(np.abs(h1[0].numpy())))
        w0, b0 = pn[0].weight[k].detach().numpy(), float(pn[0].bias[k])
        partes, resto, bias, z = suma_neurona(w0, b0, obs, nombres_obs)
        lin.append(f"   capa 1, neurona {k:2d} = tanh( {' '.join(partes)} {resto:+.2f}(otras 19) {bias:+.2f}(sesgo) )"
                   f" = tanh({z:+.2f}) = {np.tanh(z):+.2f}")
        j = int(np.argmax(np.abs(media) * u.mascara)) if np.any(u.mascara) else 0
        wj, bj = an.weight[j].detach().numpy(), float(an.bias[j])
        h2n = h2[0].numpy()
        partes, resto, bias, z = suma_neurona(wj, bj, h2n, [f"n{i}" for i in range(64)])
        lin.append(f"   salida «{corto(E.JOINTS[j])}» = {' '.join(partes)} {resto:+.2f}(otras 61) {bias:+.2f}(sesgo)"
                   f" = {z:+.3f}")
        lin.append(f"   {GRIS}servo       media de la red + ruido de exploración (σ)   = acción  → corrección pedida{FIN}")
        for i, nombre in enumerate(E.JOINTS):
            if u.mascara[i] == 0:
                continue
            corr = np.clip(accion[i], -1, 1) * 0.08
            lin.append(f"   {corto(nombre):>9}   {media[i]:+.3f} + ({accion[i] - media[i]:+.3f}, σ={sigma[i]:.2f})"
                       f"          = {accion[i]:+.3f}  → {np.degrees(corr):+5.2f}°   {barra(corr, 0.08, 10)}")

        # 3. Crítico
        lin.append(f"{AZUL}{NEGRITA}3) CRÍTICO 22→64→64→1:{FIN} desde aquí espera ganar V(s) = {color(valor, '+.2f')}"
                   f" de premio futuro {GRIS}(lo compara después con lo que de verdad pase){FIN}")

        # 4. Cuerpo y 5. Recompensa
        roll, pitch, h, dx = info["roll"], info["pitch"], info["height"], info["dx"]
        lin.append(f"{AZUL}{NEGRITA}4) CUERPO EN EL SIMULADOR{FIN} (solo lo usa la recompensa): altura h = {h:.3f} m"
                   f"   roll = {np.degrees(roll):+5.1f}°   pitch = {np.degrees(pitch):+5.1f}°   avance dx = {dx * 1000:+.2f} mm")
        w = E.NovaRealEnv.pesos
        t = info["terminos"]
        lat = info["lat"]
        formula = {
            "vivo": "premio fijo por seguir de pie",
            "avance": f"{w.get('avance', 18):g} × dx = {w.get('avance', 18):g} × {dx:+.5f}",
            "actitud": f"−{w.get('actitud', 8):g} × (roll² + pitch²) = −{w.get('actitud', 8):g} × ({roll:+.3f}² + {pitch:+.3f}²)",
            "altura": f"−25 × (h − 0,235)² = −25 × ({h:.3f} − 0,235)²",
            "base": "−0,25 × |ángulos − marcha base|²",
            "correccion": "−0,04 × |corrección|²",
            "lateral": f"−{w.get('lateral', 0):g} × y² = −{w.get('lateral', 0):g} × {lat:+.4f}²",
            "giro": f"−{w.get('giro', 0):g} × giro²",
            "suavidad": f"−{w.get('suavidad', 0):g} × Σ(cambio de corrección / 1,15°)²",
            "coxas": f"−{w.get('coxas', 0):g} × media(desvío coxas en °²)",
            "giro_ciclo": f"−{w.get('giro_ciclo', 0):g} × (giro del ciclo en °)²",
        }
        lin.append(f"{AZUL}{NEGRITA}5) RECOMPENSA DE ESTE PASO{FIN}")
        for nombre in E.TERMINOS:
            if nombre not in t:
                continue
            v = t[nombre]
            lin.append(f"   {nombre:>10} {color(v):>18}  {barra(v, 1.0, 12)}  {GRIS}{formula[nombre]}{FIN}")
        lin.append(f"   {NEGRITA}{'TOTAL r':>10}{FIN} {color(r):>18}  {barra(r, 1.0, 12)}"
                   f"   acumulado del episodio: {color(info['retorno_ep'], '+.2f')}")
        hist = self.ev.historial[-8:]
        lin.append(f"   {GRIS}retornos de los últimos episodios: {' '.join(f'{v:+.1f}' for v in hist) or '—'}{FIN}")
        mostrar(lin)

        if term:
            causa = []
            if h < 0.12:
                causa.append(f"altura {h:.3f} m < 0,12 m")
            if abs(roll) > 0.6:
                causa.append(f"|roll| = {abs(np.degrees(roll)):.1f}° > 34,4°")
            if abs(pitch) > 0.6:
                causa.append(f"|pitch| = {abs(np.degrees(pitch)):.1f}° > 34,4°")
            print(f"\n{ROJO}{NEGRITA}  ✖ CAÍDA: {', '.join(causa) or 'estado inválido'} → el episodio termina.{FIN}\n"
                  f"{ROJO}  Desde aquí ya no suma premios ni castigos (futuro = 0); el crítico esperaba {valor:+.2f}.\n"
                  f"  Esa diferencia se reparte como ventaja entre las acciones que llevaron a la caída.{FIN}")
            time.sleep(self.pausa_caida)
        elif info.get("TimeLimit.truncated"):
            print(f"\n{VERDE}{NEGRITA}  ✔ Episodio completo sin caer (retorno {info['retorno_ep']:+.2f}). Se reinicia.{FIN}")
            time.sleep(self.pausa_caida / 2)
        time.sleep(max(0.0, self.pausa - (time.time() - t0)))
        return True


# ----------------------------------------------------------------------------------------------------------
# PPO que explica su actualización.
# ----------------------------------------------------------------------------------------------------------
class PPOEnVivo(PPO):
    pasadas = 4
    pausa_aprender = 3.0
    panel = None

    def _evaluar(self, obs, act):
        with torch.no_grad():
            v, logp, _ = self.policy.evaluate_actions(obs, act)
            media = self.policy.get_distribution(obs).distribution.mean
        return v.flatten().numpy(), logp.numpy(), media.numpy()

    def train(self):
        buf = self.rollout_buffer
        n = buf.buffer_size
        obs = torch.as_tensor(buf.observations.reshape(n, -1), dtype=torch.float32)
        act = torch.as_tensor(buf.actions.reshape(n, -1), dtype=torch.float32)
        adv, ret = buf.advantages.flatten(), buf.returns.flatten()
        val, rew, ini = buf.values.flatten(), buf.rewards.flatten(), buf.episode_starts.flatten()
        v0, lp0, m0 = self._evaluar(obs, act)
        antes = {k: p.detach().clone() for k, p in self.policy.named_parameters()}
        # SB3 normaliza la ventaja en cada lote: lo que cuenta es si el paso fue mejor o peor que el promedio.
        an = (adv - adv.mean()) / (adv.std() + 1e-8)
        bueno, malo = int(np.argmax(an[:-1])), int(np.argmin(an[:-1]))
        mascara = self.panel.ev.env.unwrapped.mascara if self.panel else np.ones(act.shape[1])

        print(f"\033[2J\033[H{NEGRITA}═══ FIN DE LA PRÁCTICA {self.panel.practica if self.panel else ''}: "
              f"{n} pasos guardados. AHORA LA RED APRENDE (el simulador se detiene) ═══{FIN}\n")
        print(f"{AZUL}{NEGRITA}1) El crítico compara lo que esperaba con lo que pasó → VENTAJA de cada paso{FIN}")
        print(f"   δ = r + γ·V(siguiente) − V(ahora)   (γ = {self.gamma}); la ventaja A suma los δ futuros"
              f" con peso (γ·λ)^k, λ = {self.gae_lambda}")
        for etiqueta, i in (("MEJOR paso", bueno), ("PEOR paso", malo)):
            if i + 1 < n:
                vsig = 0.0 if ini[i + 1] else val[i + 1]
                d = rew[i] + self.gamma * vsig - val[i]
                print(f"   {etiqueta:>10} (#{i + 1:3d}): δ = {rew[i]:+.3f} + {self.gamma}×({vsig:+.2f}) − ({val[i]:+.2f})"
                      f" = {color(d, '+.3f')}   →  A = {adv[i]:+.2f}, normalizada {color(an[i], '+.2f')}"
                      f"   {'mejor que el promedio: REFORZAR' if an[i] > 0 else 'peor que el promedio: EVITAR'}")
        print(f"   ventajas de la práctica: media {adv.mean():+.2f}, de {adv.min():+.2f} a {adv.max():+.2f}."
              f" Se normalizan (A − media) / desviación: {int((an > 0).sum())} pasos a reforzar y"
              f" {int((an < 0).sum())} a evitar")
        tira = "".join((VERDE if an[i] > 0 else ROJO) + "█" + FIN for i in range(0, n, max(1, n // 80)))
        print(f"   ventaja por paso (verde = reforzar, rojo = evitar):\n   {tira}\n")
        time.sleep(self.pausa_aprender)

        print(f"{AZUL}{NEGRITA}2) Ajuste de las dos redes: {self.pasadas} pasadas sobre los {n} pasos,"
              f" en lotes de {self.batch_size}{FIN}")
        print(f"   actor: sube la probabilidad de las acciones con A > 0 y baja la de A < 0 (cada cambio limitado"
              f" a ±{self.clip_range(1):.0%})")
        print(f"   crítico: ajusta V(s) hacia el retorno real (mínimos cuadrados)")
        n_ep = self.n_epochs
        self.n_epochs = 1
        for e in range(1, self.pasadas + 1):
            super().train()
            v1, lp1, _ = self._evaluar(obs, act)
            lg = self.logger.name_to_value
            print(f"   pasada {e}: pérdida actor {lg.get('train/policy_gradient_loss', 0):+.4f} · "
                  f"pérdida crítico {lg.get('train/value_loss', 0):8.3f} · "
                  f"cambio de la política (KL) {lg.get('train/approx_kl', 0):.4f} · "
                  f"recortados {lg.get('train/clip_fraction', 0):.0%} · "
                  f"prob. mejor ×{np.exp(lp1[bueno] - lp0[bueno]):.3f} · prob. peor ×{np.exp(lp1[malo] - lp0[malo]):.3f}")
            time.sleep(self.pausa_aprender / 3)
        self.n_epochs = n_ep
        v1, lp1, m1 = self._evaluar(obs, act)

        print(f"\n{AZUL}{NEGRITA}3) Qué cambió en las redes{FIN}")
        for etiqueta, i in (("MEJOR", bueno), ("PEOR", malo)):
            j = int(np.argmax(np.abs(m1[i] - m0[i]) * mascara))
            print(f"   paso {etiqueta} (#{i + 1}, A normalizada = {an[i]:+.2f}): la probabilidad de repetir esa acción cambió"
                  f" ×{np.exp(lp1[i] - lp0[i]):.3f}")
            print(f"      {corto(E.JOINTS[j])}: la red decía {m0[i, j]:+.3f}, ahora {m1[i, j]:+.3f}; la acción tomada fue"
                  f" {act[i, j]:+.3f} → {'se ACERCÓ' if abs(m1[i, j] - act[i, j]) < abs(m0[i, j] - act[i, j]) else 'se ALEJÓ'}")
            print(f"      crítico en esa situación: esperaba {v0[i]:+.2f}, ahora {v1[i]:+.2f}"
                  f" (retorno real {ret[i]:+.2f})")
        da = sum(float((p.detach() - antes[k]).norm() ** 2) for k, p in self.policy.named_parameters()
                 if "value" not in k and "vf" not in k) ** 0.5
        dc = sum(float((p.detach() - antes[k]).norm() ** 2) for k, p in self.policy.named_parameters()
                 if "value" in k) ** 0.5
        w = self.policy.action_net.weight
        wa = antes["action_net.weight"]
        fila, col = np.unravel_index(int(torch.argmax((w.detach() - wa).abs() * torch.as_tensor(mascara[:, None],
                                                                                      dtype=torch.float32))), w.shape)
        print(f"   pesos: el actor cambió {da:.4f} en total y el crítico {dc:.4f}; por ejemplo, el peso de la neurona"
              f" n{col} hacia «{corto(E.JOINTS[fila])}» pasó de {wa[fila, col]:+.4f} a {w[fila, col]:+.4f}")
        print(f"   ruido de exploración σ medio: {float(torch.exp(self.policy.log_std).mean()):.3f}"
              f" (baja a medida que la red se vuelve más segura)")
        print(f"\n{GRIS}   Sigue practicando con la red nueva...{FIN}")
        time.sleep(self.pausa_aprender * 2)
        if self.panel:
            self.panel.practica += 1
        print("\033[2J", end="")


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--config", type=Path, default=HERE / "ppo_v31_gateo/semilla_4009",
                    help="carpeta con metadata.json (marcha, pesos de la recompensa y servos)")
    ap.add_argument("--politica", type=Path, help="policy.zip para partir de una red ya entrenada")
    ap.add_argument("--pausa", type=float, default=0.25, help="segundos reales por paso de control (0,03 s simulados)")
    ap.add_argument("--cada", type=int, default=1, help="redibujar el panel cada N pasos")
    ap.add_argument("--pausa-caida", type=float, default=4.0, help="segundos detenido al caer")
    ap.add_argument("--pausa-aprender", type=float, default=3.0, help="segundos para leer cada parte del aprendizaje")
    ap.add_argument("--empujon", type=float, default=0.0, help="empujón lateral en N (20 lo tumba; 0 = sin empujones)")
    ap.add_argument("--empujon-cada", type=float, default=2.0, help="segundos simulados entre empujones")
    ap.add_argument("--n-steps", type=int, default=200, help="pasos por práctica antes de aprender (original: 2048)")
    ap.add_argument("--lote", type=int, default=50, help="tamaño de lote (original: 256)")
    ap.add_argument("--pasadas", type=int, default=4, help="pasadas por actualización (original: 10)")
    ap.add_argument("--lr", type=float, default=3e-4)
    ap.add_argument("--ciclos", type=int, default=2, help="ciclos de marcha por episodio (original: 6)")
    ap.add_argument("--practicas", type=int, default=20, help="cuántas prácticas hacer")
    ap.add_argument("--sin-ventana", action="store_true", help="solo la consola")
    ap.add_argument("--seed", type=int, default=7)
    a = ap.parse_args()

    base, md, dt = crear_entorno(a.config, a.ciclos, a.seed)
    ventana = None if a.sin_ventana else Ventana(base, f"PPO en vivo · {md['marcha']['tipo']}")
    env = EnVivo(base, ventana, a.empujon, a.empujon_cada)
    PPOEnVivo.pasadas, PPOEnVivo.pausa_aprender = a.pasadas, a.pausa_aprender
    if a.politica:
        model = PPOEnVivo.load(a.politica, env=env, device="cpu",
                               custom_objects=dict(n_steps=a.n_steps, batch_size=a.lote, learning_rate=a.lr,
                                                   target_kl=None))
    else:
        model = PPOEnVivo("MlpPolicy", env, seed=a.seed, verbose=0, n_steps=a.n_steps, batch_size=a.lote,
                          learning_rate=a.lr, device="cpu")
    panel = Panel(env, a.pausa, a.cada, a.pausa_caida)
    PPOEnVivo.panel = panel
    print("\033[2J", end="")
    try:
        model.learn(total_timesteps=a.practicas * a.n_steps, callback=panel)
    except KeyboardInterrupt:
        print(f"\n{GRIS}Detenido.{FIN}")
    finally:
        if ventana:
            ventana.cerrar()


if __name__ == "__main__":
    main()
