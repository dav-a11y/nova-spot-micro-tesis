#!/usr/bin/env python3
"""Ver en MuJoCo las políticas de levantarse y acostarse (2-dic-2026).

En vivo (por defecto): una ventana que repite episodios y, antes de cada uno, carga la copia más reciente de
ppo_<modo>/intermedias/, así se ve cómo va aprendiendo mientras entrena. Con --modo ambos alterna las dos.
Video (--video x.mp4): graba las tomas pedidas con --tomas (cada toma es un episodio) de una copia concreta.

Como en el entrenamiento, el torque de los servos y demás cambian al azar en cada episodio; se muestra en el
rótulo. --torque fija el torque (N·m). --determinista usa la acción media de la red (sin la exploración).
Ejemplos:
  ../../.venv-mujoco/bin/python ver_postura.py --modo ambos
  ../../.venv-mujoco/bin/python ver_postura.py --modo levantarse --copia ppo_levantarse/intermedias/policy_00025000.zip \
      --tomas 3 --video videos/levantarse_inicio.mp4 --titulo "Levantarse: inicio del entrenamiento"
"""
import argparse
import os
import subprocess
from pathlib import Path

import mujoco
import torch
import numpy as np
from PIL import Image, ImageDraw, ImageFont
from stable_baselines3 import PPO

import postura_env as P

HERE = Path(__file__).resolve().parent
FUENTE = "/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf"


def ultima(modo):
    copias = sorted((HERE / f"ppo_{modo}" / "intermedias").glob("policy_*.zip"))
    return copias[-1] if copias else None


def pasos_de(copia):
    try:
        return int(copia.stem.split("_")[1])
    except (IndexError, ValueError):
        return None


class Pantalla:
    def __init__(self, ancho, alto, video=None):
        self.ancho, self.alto = ancho, alto
        self.fuente = ImageFont.truetype(FUENTE, 26)
        self.chica = ImageFont.truetype(FUENTE, 20)
        entrada = ["-f", "rawvideo", "-pix_fmt", "rgb24", "-s", f"{ancho}x{alto}", "-r", f"{1 / P.CONTROL_DT:.0f}",
                   "-i", "-"]
        if video:
            Path(video).parent.mkdir(parents=True, exist_ok=True)
            cmd = ["ffmpeg", "-y", "-loglevel", "error", *entrada, "-c:v", "libx264", "-pix_fmt", "yuv420p",
                   "-crf", "21", "-movflags", "+faststart", str(video)]
        else:
            cmd = ["ffplay", "-loglevel", "error", "-window_title", "Levantarse / acostarse - PPO en vivo",
                   "-fflags", "nobuffer", "-f", "rawvideo", "-pixel_format", "rgb24", "-video_size",
                   f"{ancho}x{alto}", "-framerate", f"{1 / P.CONTROL_DT:.0f}", "-i", "-"]
        env = dict(os.environ, SDL_AUDIODRIVER="dummy")
        self.p = subprocess.Popen(cmd, stdin=subprocess.PIPE, env=env)
        self.video = video

    def cuadro(self, rgb, lineas, color=(255, 255, 255)):
        im = Image.fromarray(rgb)
        d = ImageDraw.Draw(im)
        d.rectangle([0, 0, self.ancho, 44 + 28 * (len(lineas) - 1)], fill=(0, 0, 0))
        d.text((16, 8), lineas[0], font=self.fuente, fill=color)
        for i, t in enumerate(lineas[1:]):
            d.text((16, 44 + 28 * i), t, font=self.chica, fill=(220, 220, 220))
        self.p.stdin.write(np.asarray(im).tobytes())

    def cerrar(self):
        self.p.stdin.close()
        self.p.wait()


def episodio(pant, cam, modo, copia, titulo, toma, det, torque, semilla, tiempo_real):
    import time
    env = P.PosturaEnv(modo, seed=semilla, torque=torque)
    env.model.vis.global_.offwidth, env.model.vis.global_.offheight = pant.ancho, pant.alto
    r = mujoco.Renderer(env.model, pant.alto, pant.ancho)
    modelo = PPO.load(copia, device="cpu") if copia else None
    torch.manual_seed(semilla)      # la exploración de la política se repite igual con la misma semilla
    obs, _ = env.reset(seed=semilla)
    base = env.base
    n = pasos_de(copia) if copia else None
    cab = titulo or f"{modo.capitalize()} · {'pasos de entrenamiento: ' + format(n, ',').replace(',', '.') if n is not None else 'solo trayectoria base'}"
    fin, estado, color = False, "", (255, 255, 255)
    k = 0
    extra = 25   # 0,5 s quieto al final para ver el resultado
    while k < env.max_pasos + extra:
        t = time.time()
        if not fin:
            act = np.zeros(12) if modelo is None else modelo.predict(obs, deterministic=det)[0]
            obs, _, term, trunc, info = env.step(act)
            if term or trunc:
                fin = True
                if term:
                    estado, color = "SE CAYÓ", (255, 90, 90)
                elif info["exito"]:
                    estado, color = ("QUEDÓ DE PIE" if modo == "levantarse" else "QUEDÓ ACOSTADO"), (120, 255, 120)
                else:
                    estado, color = "NO LO LOGRÓ", (255, 200, 80)
        else:
            mujoco.mj_step(env.model, env.data)   # si se cayó, que se vea caer
        cam.lookat[:] = [env.data.xpos[base][0], env.data.xpos[base][1], 0.10]
        r.update_scene(env.data, camera=cam)
        lineas = [cab + (f"   —   {estado}" if estado else ""),
                  f"{toma}tiempo {min(k, env.max_pasos) * P.CONTROL_DT:.1f} s   altura del cuerpo "
                  f"{env.data.xpos[base][2] * 100:.1f} cm   torque servos {env.tau:.2f} N·m"]
        pant.cuadro(r.render(), lineas, color if estado else (255, 255, 255))
        k += 1
        if tiempo_real:
            time.sleep(max(0.0, P.CONTROL_DT - (time.time() - t)))
    r.close()
    return estado


def resultado(modo, copia, det, torque, semilla):
    """Corre el episodio sin dibujarlo y devuelve caida / exito / no."""
    env = P.PosturaEnv(modo, seed=semilla, torque=torque)
    modelo = PPO.load(copia, device="cpu") if copia else None
    torch.manual_seed(semilla)
    obs, _ = env.reset(seed=semilla)
    while True:
        act = np.zeros(12) if modelo is None else modelo.predict(obs, deterministic=det)[0]
        obs, _, term, trunc, info = env.step(act)
        if term or trunc:
            return "caida" if term else ("exito" if info["exito"] else "no")


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--modo", default="ambos", choices=("levantarse", "acostarse", "ambos"))
    ap.add_argument("--copia", type=Path, help="policy_*.zip concreta (si no, la más reciente en cada episodio)")
    ap.add_argument("--nominal", action="store_true", help="sin política: solo la trayectoria base")
    ap.add_argument("--video", type=Path)
    ap.add_argument("--tomas", type=int, default=0, help="número de episodios (0 = sin fin en vivo)")
    ap.add_argument("--titulo")
    ap.add_argument("--semilla", type=int, default=1000)
    ap.add_argument("--torque", type=float)
    ap.add_argument("--determinista", action="store_true")
    ap.add_argument("--quiero", help="resultado buscado en cada toma, p. ej. caida,no,caida (exito, no, caida): "
                    "se prueban semillas hasta dar con él; así se eligen las tomas del video")
    ap.add_argument("--ancho", type=int, default=960)
    ap.add_argument("--alto", type=int, default=600)
    a = ap.parse_args()
    pant = Pantalla(a.ancho, a.alto, a.video)
    modos = ("levantarse", "acostarse") if a.modo == "ambos" else (a.modo,)
    i, semilla = 0, a.semilla
    try:
        while a.tomas == 0 or i < a.tomas:
            modo = modos[i % len(modos)]
            copia = None if a.nominal else (a.copia or ultima(modo))
            cam = mujoco.MjvCamera()
            cam.distance, cam.azimuth, cam.elevation = 0.85, 135.0, -15.0
            toma = f"Toma {i + 1}   " if a.tomas else ""
            if a.quiero:
                buscado = a.quiero.split(",")[i % len(a.quiero.split(","))]
                while resultado(modo, copia, a.determinista, a.torque, semilla) != buscado:
                    semilla += 1
            est = episodio(pant, cam, modo, copia, a.titulo, toma, a.determinista, a.torque,
                           semilla, a.video is None)
            semilla += 1
            print(f"{modo} {copia.name if copia else 'base'} toma {i + 1} semilla {semilla - 1}: {est}", flush=True)
            i += 1
    except BrokenPipeError:
        pass
    finally:
        try:
            pant.cerrar()
        except BrokenPipeError:
            pass


if __name__ == "__main__":
    main()
