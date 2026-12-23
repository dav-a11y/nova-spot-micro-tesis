#!/usr/bin/env python3
"""Ver en MuJoCo, una tras otra, cómo camina cada arquitectura de la ablación (17-dic-2026).

Por cada marcha y red usa la mejor copia de la semilla con más viabilidad (…/<marcha>_<red>/semilla_<s>/mejor/), en
el piso y sin aleatorización. Cada simulación dura --segundos; si el robot cae, se reinicia y sigue hasta completar
el tiempo. Encima de la imagen se escribe la marcha, la red, la semilla y su viabilidad.
Uso (desde la raíz del repo):
  .venv-mujoco/bin/python 11_Extension_Ablacion_Arquitecturas/ver_arquitecturas_mujoco.py [--marchas trote galope carrera]
      [--redes base a1 a3 a4 a5] [--segundos 60] [--video carpeta]   (con --video graba .mp4 en vez de mostrar)
"""
import argparse
import csv
import os
import subprocess
import sys
import time
from pathlib import Path

import numpy as np

RAIZ = Path(__file__).resolve().parents[1]
ENT = RAIZ / "06_Aprendizaje_PPO/entrenamiento_real_20261016"
DATOS = ENT / "ablacion_arquitecturas_20261217"
sys.path.insert(0, str(ENT))
CAPAS = {"base": "64 tanh-64 tanh", "a1": "128 tanh-64 tanh-32 tanh", "a3": "64 relu-64 relu",
         "a4": "128 relu-64 tanh", "a5": "128 relu-64 relu-32 tanh"}


def mejor_semilla(marcha, red):
    filas = [f for f in csv.DictReader((DATOS / "resumen_semillas.csv").open())
             if f["marcha"] == marcha and f["red"] == red]
    f = max(filas, key=lambda f: float(f["viabilidad_60ep"]))
    return f["semilla"], float(f["viabilidad_60ep"])


def mostrar(marcha, red, segundos, ancho=1280, alto=720, video=None):
    """Muestra (ffplay) o graba (ffmpeg, si video es una carpeta) una red; devuelve avance, deriva, inclinación y caídas."""
    import mujoco
    from stable_baselines3 import PPO
    import ver_politica_mujoco as V
    semilla, viab = mejor_semilla(marcha, red)
    carpeta = DATOS / f"{marcha}_{red}" / f"semilla_{semilla}"
    modelo = PPO.load(carpeta / "mejor" / "policy.zip", device="cpu")
    env, obs, md, dt = V.preparar(carpeta, False, segundos)
    base = mujoco.mj_name2id(env.model, mujoco.mjtObj.mjOBJ_BODY, "base_link")
    env.model.vis.global_.offwidth = max(env.model.vis.global_.offwidth, ancho)
    env.model.vis.global_.offheight = max(env.model.vis.global_.offheight, alto)
    r = mujoco.Renderer(env.model, alto, ancho)
    cam = mujoco.MjvCamera()
    cam.distance, cam.azimuth, cam.elevation = 0.9, 135.0, -18.0
    titulo = f"{marcha.upper()}  ·  red {red} ({CAPAS[red]})  ·  semilla {semilla}  ·  viabilidad {viab:.0f} %"
    rotulo = titulo.replace("%", "\\%")   # drawtext usa % para expansiones
    fuente = "/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf"
    filtro = (f"pad=iw:ih+60:0:60:0x1E2761,drawtext=fontfile={fuente}:text='{rotulo}':x=(w-tw)/2:y=16:"
              "fontsize=26:fontcolor=white")
    entorno = dict(os.environ); entorno["SDL_AUDIODRIVER"] = "dummy"
    entrada = ["-f", "rawvideo", "-pixel_format", "rgb24", "-video_size", f"{ancho}x{alto}",
               "-framerate", f"{1 / dt:.4f}"]
    if video:
        Path(video).mkdir(parents=True, exist_ok=True)
        archivo = Path(video) / f"{marcha}_{red}.mp4"
        cmd = ["ffmpeg", "-y", "-loglevel", "error", *entrada, "-i", "-", "-vf", filtro, "-c:v", "libx264",
               "-preset", "slow", "-crf", "30", "-pix_fmt", "yuv420p", "-movflags", "+faststart", str(archivo)]
    else:
        cmd = ["ffplay", "-loglevel", "error", "-autoexit", "-window_title", titulo, *entrada, "-vf", filtro, "-i", "-"]
    sal = subprocess.Popen(cmd, stdin=subprocess.PIPE, env=entorno)
    x0, y0 = (float(v) for v in env.data.xpos[base][:2])
    caidas = 0; avance = deriva = incl = 0.0
    for _ in range(int(segundos / dt)):
        t = time.time()
        obs, _, term, trunc, _ = env.step(modelo.predict(obs, deterministic=True)[0])
        roll, pitch, _ = env._cuerpo()
        incl = max(incl, float(np.degrees(max(abs(roll), abs(pitch)))))
        if term or trunc:
            avance += float(env.data.xpos[base][0]) - x0
            deriva += abs(float(env.data.xpos[base][1]) - y0)
            caidas += int(term)
            obs, _ = env.reset(seed=901)
            x0, y0 = (float(v) for v in env.data.xpos[base][:2])
        cam.lookat[:] = env.data.xpos[base]
        r.update_scene(env.data, camera=cam)
        try:
            sal.stdin.write(r.render().tobytes())
        except BrokenPipeError:
            break
        if not video:
            time.sleep(max(0.0, dt - (time.time() - t)))
    avance += float(env.data.xpos[base][0]) - x0
    deriva += abs(float(env.data.xpos[base][1]) - y0)
    try:
        sal.stdin.close()
    except BrokenPipeError:
        pass
    sal.wait()
    fila = dict(marcha=marcha, red=red, capas=CAPAS[red], semilla=semilla, viabilidad_60ep=viab,
                avance_m=round(avance, 2), deriva_m=round(deriva, 2), inclinacion_max_deg=round(incl, 1), caidas=caidas)
    print(f"{marcha:8s} {red:5s} semilla {semilla}  viabilidad {viab:5.1f} %  →  avance {avance:+.2f} m, "
          f"deriva {deriva:.2f} m, incl. máx {incl:.1f}°, caídas {caidas}", flush=True)
    return fila


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--marchas", nargs="+", default=["trote", "galope", "carrera"])
    ap.add_argument("--redes", nargs="+", default=["base", "a1", "a3", "a4", "a5"])
    ap.add_argument("--segundos", type=float, default=60)
    ap.add_argument("--video", type=Path, help="grabar un .mp4 por red en esta carpeta (y resultados.csv) en vez de mostrar")
    a = ap.parse_args()
    filas = [mostrar(m, q, a.segundos, video=a.video) for m in a.marchas for q in a.redes]
    if a.video:
        with (a.video / "resultados.csv").open("w", newline="") as f:
            w = csv.DictWriter(f, fieldnames=list(filas[0])); w.writeheader(); w.writerows(filas)


if __name__ == "__main__":
    main()
