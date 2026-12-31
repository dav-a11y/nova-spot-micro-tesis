#!/usr/bin/env python3
"""Simulación interactiva: maneja el Nova con el teclado (fase 1, hito H1).

    G / T / W     gateo / trote / galope (cambia sin reiniciar; los desfases se deslizan en 1 s)
    ↑ ↓           avanzar / retroceder            ← →   dirección (como un carro: solo giran con ↑ o ↓)
    A / Z         subir / bajar el cuerpo          espacio   empujón lateral (prueba de perturbación)
    R             reiniciar                        Esc       salir

Teclado → GestorComandos (suaviza y recorta por marcha) → controlador → Nova12 (impedancia) → MuJoCo.
Sin opciones el controlador es la MARCHA NOMINAL (sin aprendizaje). Con --politica (31-dic) maneja la política MAPPO
entrenada: el teclado da el mismo comando y la red de cada pata corrige la marcha nominal (modo residuo).

La imagen se dibuja con el renderizador de MuJoCo y se muestra en una ventana de Tk (ya instalada); el visor
interactivo de MuJoCo no se usa porque se colgaba con el controlador gráfico de este PC.

Uso:   .venv-mujoco/bin/python 12_Proyecto_Multiagente/codigo/teclado/simulacion_teclado.py
       … --politica 12_Proyecto_Multiagente/corridas/estable_B_s3/politica.pt
       … --guion "g:3,up:5,t:1,up+left:6,w:1,up:5" --video h1.mp4   (sin ventana: sigue un guion y graba)
"""
from __future__ import annotations

import argparse
import subprocess
import sys
import time
import tkinter as tk
from pathlib import Path

import mujoco
import numpy as np

CODIGO = Path(__file__).resolve().parents[1]
for sub in ("comandos", "robots", "marchas", "entornos", "mappo"):
    sys.path.insert(0, str(CODIGO / sub))
from interfaz_comando import GestorComandos, froude  # noqa: E402
from marchas_nominales import MarchaNominal  # noqa: E402
from nova12 import Nova12  # noqa: E402
from teclado import comando_desde_teclas  # noqa: E402

ANCHO, ALTO = 800, 500
TECLAS = {"Up": "up", "Down": "down", "Left": "left", "Right": "right", "g": "g", "t": "t", "w": "w"}


class Simulacion:
    def __init__(self, politica: Path | None = None, terreno: float = 0.0):
        self.env = None
        if politica:                                       # la política MAPPO maneja el robot dentro del entorno
            import torch
            from evaluar import cargar
            from locomocion_multiagente import Configuracion, LocomocionMultiagente
            self.torch = torch
            self.actor, self.norm, modo = cargar(politica)
            self.env = LocomocionMultiagente(Configuracion(modo_accion=modo, duracion_s=1e9, prob_empujon=0.0,
                                                           terreno_max=terreno, terreno_modo="fijo"))
            self.obs = self.env.reset(semilla=0)
            self.robot = self.env.robot
        else:
            self.robot = Nova12(dt_control=0.02)
            self.gestor = GestorComandos(dt=self.robot.dt)
        self.marcha_nominal = MarchaNominal()
        self.marcha = "gateo"
        self.altura = 0.20
        self.pulsadas = set()
        self.empujon = 0
        self.render = mujoco.Renderer(self.robot.m, ALTO, ANCHO)
        self.cam = mujoco.MjvCamera()
        self.opcion = mujoco.MjvOption()
        self.opcion.flags[mujoco.mjtVisFlag.mjVIS_RANGEFINDER] = False      # sin dibujar los rayos de profundidad
        self.cam.distance, self.cam.azimuth, self.cam.elevation = 0.9, 135.0, -20.0
        self.x0 = self.robot.lecturas()["pos"][0]

    def reiniciar(self):
        if self.env:
            self.obs = self.env.reset(semilla=0)                 # semilla fija: siempre el mismo relieve
            mujoco.mjr_uploadHField(self.robot.m, self.render._mjr_context, self.env.hf)
        else:
            self.robot.reset()
        self.x0 = self.robot.lecturas()["pos"][0]

    def paso(self):
        objetivo, self.marcha = comando_desde_teclas(self.pulsadas, self.marcha, self.altura)
        if self.env:
            e = self.env
            e.objetivo, e.proximo_cambio = objetivo, 10 ** 12
            if self.empujon > 0:
                e.fuerza, e.empujon, self.empujon = np.array([0.0, 6.0, 0.0]), self.empujon, 0
            with self.torch.no_grad():
                acc = self.actor.distribucion(self.norm(self.torch.as_tensor(self.obs["patas"]))).mean.clamp(-1, 1).numpy()
            self.obs, *_ = e.paso(acc)
            self.gestor = e.gestor
            return e.comando
        comando = self.gestor.actualizar(objetivo)
        q = self.marcha_nominal.paso(self.robot.dt, comando, self.gestor.parametros_marcha())
        if self.empujon > 0:
            self.robot.empujar(np.array([0.0, 6.0, 0.0])); self.empujon -= 1
        else:
            self.robot.empujar(np.zeros(3))
        self.robot.paso(q)
        return comando

    def imagen(self):
        self.cam.lookat[:] = self.robot.d.xpos[self.robot.base]
        self.render.update_scene(self.robot.d, camera=self.cam, scene_option=self.opcion)
        return self.render.render()

    def texto(self, c):
        lect = self.robot.lecturas()
        p = self.gestor.parametros_marcha()
        return (f"Marcha: {self.marcha.upper()}{'  (transición)' if p['transicion'] else ''}   "
                f"vx {c.vx:+.2f} m/s   giro {c.giro:+.2f} rad/s   altura {c.altura:.2f} m   "
                f"Froude {froude(abs(c.vx)):.3f}   avance {lect['pos'][0] - self.x0:+.2f} m"
                f"{'   ¡CAÍDA! (R reinicia)' if lect['altura'] < 0.10 else ''}")


def ventana(politica=None, terreno=0.0):
    sim = Simulacion(politica, terreno)
    raiz = tk.Tk()
    raiz.title(("MAPPO · " if politica else "Marcha nominal · ") + "Nova 12 · teclado (G/T/W marcha, ↑↓ avanzar/retroceder, ←→ dirección con ↑ o ↓, A/Z altura, espacio empujón)")
    lienzo = tk.Label(raiz); lienzo.pack()
    estado = tk.Label(raiz, font=("DejaVu Sans Mono", 11), anchor="w", justify="left"); estado.pack(fill="x")
    ayuda = tk.Label(raiz, text="G gateo · T trote · W galope · ↑↓ avanzar/retroceder · ←→ dirección (solo con ↑ o ↓) · A/Z altura · "
                                "espacio empujón · R reiniciar · Esc salir", fg="#555"); ayuda.pack()

    def presionar(e):
        k = e.keysym
        if k in TECLAS: sim.pulsadas.add(TECLAS[k])
        elif k in ("a", "A"): sim.altura = min(0.24, sim.altura + 0.01)
        elif k in ("z", "Z"): sim.altura = max(0.14, sim.altura - 0.01)
        elif k == "space": sim.empujon = 5
        elif k in ("r", "R"): sim.reiniciar()
        elif k == "Escape": raiz.destroy()

    def soltar(e):
        if e.keysym in TECLAS and e.keysym not in ("g", "t", "w"):
            sim.pulsadas.discard(TECLAS[e.keysym])
        if e.keysym in ("g", "t", "w"):
            sim.pulsadas.discard(e.keysym)

    raiz.bind("<KeyPress>", presionar); raiz.bind("<KeyRelease>", soltar)
    foto = [None]

    def ciclo():
        t = time.time()
        for _ in range(2):                                   # 2 pasos de control (40 ms) por cuadro → 25 cuadros/s
            c = sim.paso()
        img = sim.imagen()
        cab = f"P6 {ANCHO} {ALTO} 255 ".encode()
        foto[0] = tk.PhotoImage(data=cab + img.tobytes(), format="PPM")
        lienzo.configure(image=foto[0])
        estado.configure(text=sim.texto(c))
        raiz.after(max(1, int(40 - 1000 * (time.time() - t))), ciclo)

    raiz.after(10, ciclo)
    raiz.mainloop()


def guion(texto: str, video: Path | None, politica=None, terreno=0.0):
    """Sin ventana: sigue un guion 'tecla(s):segundos,…' (p. ej. 'g:3,up:5,t:1,up+left:6') y opcionalmente graba."""
    sim = Simulacion(politica, terreno)
    sal = None
    if video:
        sal = subprocess.Popen(["ffmpeg", "-y", "-loglevel", "error", "-f", "rawvideo", "-pixel_format", "rgb24",
                                "-video_size", f"{ANCHO}x{ALTO}", "-framerate", "25", "-i", "-", "-c:v", "libx264",
                                "-preset", "veryfast", "-crf", "28", "-pix_fmt", "yuv420p", str(video)],
                               stdin=subprocess.PIPE)
    for tramo in texto.split(","):
        teclas, seg = tramo.split(":")
        sim.pulsadas = set(k for k in teclas.split("+") if k and k != "nada")
        for k in range(int(float(seg) / (2 * sim.robot.dt))):
            for _ in range(2):
                c = sim.paso()
            if k == 0:
                sim.pulsadas -= {"g", "t", "w"}                     # las teclas de marcha son un toque
            if sal:
                sal.stdin.write(sim.imagen().tobytes())
        print(f"{tramo:12s} → {sim.texto(c)}", flush=True)
    if sal:
        sal.stdin.close(); sal.wait()


if __name__ == "__main__":
    ap = argparse.ArgumentParser()
    ap.add_argument("--guion", help="ejecutar sin ventana, p. ej. 'g:3,up:5,t:1,up+left:6,w:1,up:5'")
    ap.add_argument("--video", type=Path)
    ap.add_argument("--politica", type=Path, help="politica.pt del MAPPO (sin esto: marcha nominal)")
    ap.add_argument("--terreno", type=float, default=0.0, help="desnivel del terreno irregular fijo (m), con --politica")
    a = ap.parse_args()
    guion(a.guion, a.video, a.politica, a.terreno) if a.guion else ventana(a.politica, a.terreno)
