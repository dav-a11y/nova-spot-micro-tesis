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

# Los cuatro tópicos de contacto se agrupan en uno solo (mismos nodos en ambos extremos).
def agrupar(t):
    return "/nova/contacts/*" if t.startswith("/nova/contacts/") else t


P, S = {}, {}
for t, ns in pubs.items():
    P.setdefault(agrupar(t), set()).update(ns)
for t, ns in subs.items():
    S.setdefault(agrupar(t), set()).update(ns)
topicos = sorted(t for t in set(P) | set(S) if P.get(t) and S.get(t))
GRUPOS = {
    "Simulación (Gazebo)": ("#e8f1e4", ["/ros_gz_bridge", "/joint_state_broadcaster"]),
    "Control de la marcha": ("#e3ecf7", ["/gait_controller", "/ppo_residual_node", "/joint_trajectory_controller"]),
    "Monitoreo y seguridad": ("#fbeee2", ["/nova_stability_monitor", "/nova_contact_comparator", "/nova_metrics",
                                          "/nova_safety_supervisor", "/robot_state_publisher"]),
}
ETIQ = {"/nova/contacts/*": "/nova/contacts/*\\n(4 patas)", "/world/empty/dynamic_pose/info": "/world/empty/\\ndynamic_pose/info",
        "/joint_trajectory_controller/joint_trajectory": "/joint_trajectory_controller/\\njoint_trajectory"}
lineas = ['digraph G {', 'rankdir=LR; splines=true; nodesep=0.18; ranksep=0.55; newrank=true; compound=true;',
          'node [fontname="TeX Gyre Pagella", fontsize=15];', 'edge [arrowsize=0.7, penwidth=1.0, color="#444444"];',
          'graph [fontname="TeX Gyre Pagella", fontsize=16];']
for k, (nombre, (color, ns)) in enumerate(GRUPOS.items()):
    lineas.append(f'subgraph cluster_{k} {{ label="{nombre}"; style="rounded,filled"; fillcolor="{color}"; color="#999999";')
    for n in ns:
        lineas.append(f'"{n}" [shape=ellipse, style=filled, fillcolor=white];')
    lineas.append("}")
for t in topicos:
    lineas.append(f'"t{t}" [label="{ETIQ.get(t, t)}", shape=box, fontsize=13, style=filled, fillcolor="#f4f4f4"];')
    for n in sorted(P[t]):
        lineas.append(f'"{n}" -> "t{t}";')
    for n in sorted(S[t]):
        lineas.append(f'"t{t}" -> "{n}";')
lineas.append("}")
nodos = {n for t in topicos for n in P[t] | S[t]}
(SALIDA.with_suffix(".dot")).write_text("\n".join(lineas))
subprocess.run(["dot", "-Tpdf", str(SALIDA.with_suffix(".dot")), "-o", str(SALIDA.with_suffix(".pdf"))], check=True)
subprocess.run(["dot", "-Tpng", "-Gdpi=200", str(SALIDA.with_suffix(".dot")), "-o", str(SALIDA.with_suffix(".png"))], check=True)
print(len(nodos), "nodos,", len(topicos), "tópicos")
