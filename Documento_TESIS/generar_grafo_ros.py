#!/usr/bin/env python3
"""Grafo de nodos y tópicos de ROS 2 (estilo rqt_graph) a partir de `ros2 node info` (17-nov-2026).

Captura: ppo_gazebo.launch.py en Gazebo sin interfaz, 45 s después del arranque, con la política
residual politica_semilla_23.npz. Entrada: Figures/Desarrollo/ros2_node_info_20261117.txt.
Se omiten /rosout, /parameter_events, /clock, /tf_static, /robot_description y los servicios,
como hace rqt_graph con la opción «ocultar» por defecto.
"""
import re
import subprocess
from pathlib import Path

AQUI = Path(__file__).resolve().parent
INFO = AQUI / "Figures" / "Desarrollo" / "ros2_node_info_20261117.txt"
SALIDA = AQUI / "Figures" / "Desarrollo" / "grafo_ros2"
OCULTOS = {"/rosout", "/parameter_events", "/clock", "/tf_static", "/robot_description"}

pubs, subs = {}, {}
nodo, seccion = None, None
for linea in INFO.read_text().splitlines():
    if linea.startswith("### "):
        nodo = linea[4:].strip()
        continue
    s = linea.strip()
    if s.endswith(":") and not s.startswith("/"):
        seccion = s[:-1]
        continue
    m = re.match(r"(/\S+): (\S+)", s)
    if m and nodo and seccion in ("Subscribers", "Publishers"):
        t = m.group(1)
        if t in OCULTOS or "/transition_event" in t:
            continue
        (pubs if seccion == "Publishers" else subs).setdefault(t, set()).add(nodo)

topicos = sorted(t for t in set(pubs) | set(subs) if pubs.get(t) and subs.get(t))
lineas = ['digraph G {', 'rankdir=LR; splines=true; nodesep=0.25; ranksep=0.9;',
          'node [fontname="TeX Gyre Pagella", fontsize=11];', 'edge [arrowsize=0.6, penwidth=0.8];']
nodos = sorted({n for t in topicos for n in pubs[t] | subs[t]})
for n in nodos:
    lineas.append(f'"{n}" [shape=ellipse, style=filled, fillcolor="#dfe7f2"];')
for t in topicos:
    lineas.append(f'"t{t}" [label="{t}", shape=box, fontsize=9.5];')
    for n in sorted(pubs[t]):
        lineas.append(f'"{n}" -> "t{t}";')
    for n in sorted(subs[t]):
        lineas.append(f'"t{t}" -> "{n}";')
lineas.append("}")
(SALIDA.with_suffix(".dot")).write_text("\n".join(lineas))
subprocess.run(["dot", "-Tpdf", str(SALIDA.with_suffix(".dot")), "-o", str(SALIDA.with_suffix(".pdf"))], check=True)
subprocess.run(["dot", "-Tpng", "-Gdpi=200", str(SALIDA.with_suffix(".dot")), "-o", str(SALIDA.with_suffix(".png"))], check=True)
print(len(nodos), "nodos,", len(topicos), "tópicos")
