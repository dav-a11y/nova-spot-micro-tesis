"""Marchas nominales del Nova de 12 articulaciones (fase 1): controlador provisional, sin aprendizaje.

Sirve para probar la interfaz de comando y el teclado (hito H1) antes de entrenar el MAPPO. Más adelante es la
línea base contra la que se compara la política aprendida.

Cómo funciona:
  · cada pata tiene su fase φ = (t·f + desfase) mod 1; mientras φ < apoyo la pata está en el suelo y empuja hacia
    atrás; después vuela hacia adelante, levantándose hasta la altura de paso;
  · el largo del paso sale del comando: cada pata se mueve con la velocidad del cuerpo más la del giro,
    v_pata = (vx − giro·y_pata, vy + giro·x_pata); en un ciclo de apoyo la pata recorre v_pata/f;
  · la cinemática inversa del fémur y la tibia (2 eslabones de 108 y 147 mm) da los ángulos; la coxa da el
    desplazamiento lateral (abre la pata hacia afuera con ángulo positivo, en los dos lados).
"""
from __future__ import annotations

import math

import numpy as np

L1, L2 = 0.108, 0.147                         # fémur y tibia hasta la punta del pie (m), de nova12.xml
X0 = 0.016                                    # posición del pie delante de la cadera en la postura de pie (m)
COXA0 = 0.10                                  # ángulo de coxa de la postura de pie (rad)
CADERAS = {"FL": (0.095, 0.0735), "FR": (0.095, -0.0735), "RL": (-0.095, 0.0735), "RR": (-0.095, -0.0735)}
PASO_MAX = 0.08                               # largo de paso máximo (m), para que la cinemática inversa alcance


def cinematica_inversa(x: float, z: float) -> tuple:
    """Ángulos (fémur, tibia) para poner el pie en (x, z) respecto a la cadera (z negativo = abajo).
    Rodilla hacia atrás (tibia negativa), como en la postura de pie (0,42; −0,84)."""
    r2 = x * x + z * z
    c2 = (r2 - L1 * L1 - L2 * L2) / (2 * L1 * L2)
    t2 = -math.acos(max(-1.0, min(1.0, c2)))
    a, b = L1 + L2 * math.cos(t2), L2 * math.sin(t2)
    t1 = math.atan2(-x, -z) - math.atan2(b, a)
    return t1, t2


def cinematica_directa(t1: float, t2: float) -> tuple:
    return (-L1 * math.sin(t1) - L2 * math.sin(t1 + t2), -L1 * math.cos(t1) - L2 * math.cos(t1 + t2))


class MarchaNominal:
    def __init__(self):
        self.t = 0.0
        self.fases = np.zeros(4)

    def paso(self, dt: float, comando, parametros: dict) -> np.ndarray:
        """comando: Comando (vx, vy, giro, altura); parametros: de GestorComandos.parametros_marcha().
        Devuelve los 12 ángulos objetivo (FL, FR, RL, RR × coxa, fémur, tibia)."""
        f, apoyo, h = parametros["frecuencia_hz"], parametros["apoyo"], parametros["altura_paso_m"]
        self.t += dt
        en_movimiento = abs(comando.vx) + abs(comando.vy) + abs(comando.giro) > 1e-3
        z0 = -(comando.altura - 0.003)
        q = np.zeros(12)
        for i, pata in enumerate(("FL", "FR", "RL", "RR")):
            fase = (self.t * f + parametros["desfases"][i]) % 1.0
            self.fases[i] = fase
            xc, yc = CADERAS[pata]
            vxp, vyp = comando.vx - comando.giro * yc, comando.vy + comando.giro * xc
            lx = float(np.clip(vxp * apoyo / f, -PASO_MAX, PASO_MAX))
            ly = float(np.clip(vyp * apoyo / f, -PASO_MAX / 2, PASO_MAX / 2))
            if fase < apoyo:                                   # apoyo: el pie va de adelante hacia atrás
                s = fase / apoyo
                dx, dy, dz = lx / 2 - lx * s, ly / 2 - ly * s, 0.0
            else:                                              # vuelo: vuelve adelante levantándose
                s = (fase - apoyo) / (1 - apoyo)
                dx, dy = -lx / 2 + lx * s, -ly / 2 + ly * s
                dz = h * math.sin(math.pi * s) if en_movimiento else 0.0
            t1, t2 = cinematica_inversa(X0 + dx, z0 + dz)
            lado = 1.0 if pata in ("FL", "RL") else -1.0       # coxa positiva = pata hacia afuera en ambos lados
            coxa = COXA0 + lado * math.atan2(dy, -z0)
            q[3 * i:3 * i + 3] = (coxa, t1, t2)
        return q
