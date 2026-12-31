#!/usr/bin/env python3
"""Evalúa una política MAPPO (o la marcha nominal) en las 3 marchas, con comandos fijos y sin aprendizaje.

Por marcha: N episodios de 15 s, con empujones, en semillas que no se usan al entrenar (9000+). Mide:
  · caídas (%), duración media;
  · error de velocidad (|vx real − vx pedida|) y de giro;
  · recompensa por paso.
Con --video graba un episodio por marcha con la acción determinista.

Uso:
  .venv-mujoco/bin/python 12_Proyecto_Multiagente/codigo/mappo/evaluar.py --politica corridas/x/politica.pt
  .venv-mujoco/bin/python 12_Proyecto_Multiagente/codigo/mappo/evaluar.py --nominal
"""
from __future__ import annotations

import argparse
import json
import subprocess
import sys
from pathlib import Path

import mujoco
import numpy as np
import torch

CODIGO = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(CODIGO / "entornos")); sys.path.insert(0, str(CODIGO / "mappo"))
from locomocion_multiagente import Configuracion, LocomocionMultiagente  # noqa: E402
from interfaz_comando import Comando  # noqa: E402
from redes import CANDIDATAS, ActorPata, Normalizador  # noqa: E402

PRUEBAS = {"gateo": Comando(vx=0.12, giro=0.0, marcha="gateo"),
           "trote": Comando(vx=0.25, giro=0.0, marcha="trote"),
           "galope": Comando(vx=0.35, giro=0.0, marcha="galope")}


def cargar(ruta):
    e = torch.load(ruta)
    cfg = json.loads((Path(ruta).parent / "config.json").read_text())
    actor = ActorPata(cfg["dim_obs_pata"], 4, CANDIDATAS[e["candidata"]])
    actor.load_state_dict(e["actor"]); actor.eval()
    norm = Normalizador((cfg["dim_obs_pata"],)); norm.cargar(e["norm_p"])
    return actor, norm, e["modo"]


def episodio(env, politica, comando, semilla, video=None):
    obs = env.reset(semilla=semilla)
    env.objetivo, env.proximo_cambio = comando, 10 ** 9
    ev, eg, rs, n = [], [], [], 0
    if video:
        r = mujoco.Renderer(env.robot.m, 480, 800); cam = mujoco.MjvCamera()
        cam.distance, cam.azimuth, cam.elevation = 0.9, 135.0, -20.0
        sal = subprocess.Popen(["ffmpeg", "-y", "-loglevel", "error", "-f", "rawvideo", "-pixel_format", "rgb24",
                                "-video_size", "800x480", "-framerate", "50", "-i", "-", "-c:v", "libx264",
                                "-preset", "veryfast", "-crf", "28", "-pix_fmt", "yuv420p", str(video)], stdin=subprocess.PIPE)
    while True:
        if politica is None:
            acc = np.zeros((4, 4))
        else:
            actor, norm = politica
            with torch.no_grad():
                acc = actor.distribucion(norm(torch.as_tensor(obs["patas"]))).mean.clamp(-1, 1).numpy()
        obs, rew, term, trunc, info = env.paso(acc)
        n += 1; rs.append(rew)
        if n > 50:                                          # tras el arranque
            ev.append(abs(env.lect["vel"][0] - env.comando.vx)); eg.append(abs(env.lect["giro"][2] - env.comando.giro))
        if video:
            cam.lookat[:] = env.robot.d.xpos[env.robot.base]; r.update_scene(env.robot.d, camera=cam)
            sal.stdin.write(r.render().tobytes())
        if term or trunc:
            break
    if video:
        sal.stdin.close(); sal.wait()
    return dict(cayo=bool(term), pasos=n, err_vel=float(np.mean(ev)) if ev else np.nan,
                err_giro=float(np.mean(eg)) if eg else np.nan, r_paso=float(np.mean(rs)))


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--politica", type=Path)
    ap.add_argument("--nominal", action="store_true")
    ap.add_argument("--episodios", type=int, default=10)
    ap.add_argument("--video", type=Path, help="carpeta donde guardar un video por marcha")
    ap.add_argument("--terreno", type=float, default=0.0, help="desnivel del terreno irregular (m); 0 = plano")
    a = ap.parse_args()
    if a.nominal:
        politica, modo, nombre = None, "residuo", "marcha nominal"
    else:
        actor, norm, modo = cargar(a.politica)
        politica, nombre = (actor, norm), str(a.politica)
    env = LocomocionMultiagente(Configuracion(modo_accion=modo, duracion_s=15.0, terreno_max=a.terreno,
                                              terreno_modo="fijo"))
    print(f"Evaluación: {nombre} (modo {modo}" + (f", terreno irregular de {100 * a.terreno:.0f} cm)" if a.terreno else ")"))
    resumen = {}
    for marcha, com in PRUEBAS.items():
        res = [episodio(env, politica, com, 9000 + k) for k in range(a.episodios)]
        resumen[marcha] = dict(caidas_pct=100 * np.mean([x["cayo"] for x in res]),
                               err_vel=np.nanmean([x["err_vel"] for x in res]),
                               err_giro=np.nanmean([x["err_giro"] for x in res]),
                               r_paso=np.mean([x["r_paso"] for x in res]))
        s = resumen[marcha]
        print(f"  {marcha:7s} caídas {s['caidas_pct']:5.1f} %  error vel {s['err_vel']:.3f} m/s (pedida {com.vx})  "
              f"error giro {s['err_giro']:.3f}  r/paso {s['r_paso']:.3f}", flush=True)
        if a.video:
            a.video.mkdir(parents=True, exist_ok=True)
            episodio(env, politica, com, 9999, a.video / f"{marcha}.mp4")
    return resumen


if __name__ == "__main__":
    main()
