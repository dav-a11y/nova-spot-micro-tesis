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

Fluidez y 12 grados de libertad (23-dic, a pedido del usuario):
  · el vuelo del pie es una curva de Hermite cuya velocidad empata con la del apoyo en los dos extremos: no hay
    tirones al despegar ni al aterrizar;
  · el levantamiento usa sin²(π·s): empieza y termina con velocidad cero;
  · las coxas se mueven en cada paso: la pata en el aire se abre un poco (despeje) y las de apoyo se cierran para
    llevar el peso sobre ellas, como un animal; así ninguna articulación queda fija;
  · la fase se integra (reloj += f·dt), de modo que al cambiar de marcha la frecuencia cambia sin saltos de fase;
  · al detenerse, el levantamiento y el balanceo de las coxas se desvanecen suavemente.
"""
from __future__ import annotations

import math

import numpy as np

L1, L2 = 0.108, 0.147                         # fémur y tibia hasta la punta del pie (m), de nova12.xml
X0 = 0.016                                    # posición del pie delante de la cadera en la postura de pie (m)
COXA0 = 0.10                                  # ángulo de coxa de la postura de pie (rad)
CADERAS = {"FL": (0.095, 0.0735), "FR": (0.095, -0.0735), "RL": (-0.095, 0.0735), "RR": (-0.095, -0.0735)}
PASO_MAX = 0.08                               # largo de paso máximo (m), para que la cinemática inversa alcance
COXA_VUELO = 0.07                             # apertura de la coxa en el vuelo (rad, ~4°)
COXA_APOYO = 0.025                            # cierre de la coxa en el apoyo (rad), lleva el peso sobre la pata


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


def hermite(p0: float, p1: float, m: float, s: float) -> float:
    """Curva de Hermite de p0 a p1 con la misma pendiente m en los dos extremos (s de 0 a 1)."""
    s2, s3 = s * s, s * s * s
    return (2 * s3 - 3 * s2 + 1) * p0 + (s3 - 2 * s2 + s) * m + (-2 * s3 + 3 * s2) * p1 + (s3 - s2) * m


class MarchaNominal:
    def __init__(self):
        self.reloj = 0.0
        self.actividad = 0.0                                   # 0 quieto … 1 caminando (se desvanece suave)
        self.fases = np.zeros(4)

    def paso(self, dt: float, comando, parametros: dict) -> np.ndarray:
        """comando: Comando (vx, vy, giro, altura); parametros: de GestorComandos.parametros_marcha().
        Devuelve los 12 ángulos objetivo (FL, FR, RL, RR × coxa, fémur, tibia)."""
        f, apoyo, h = parametros["frecuencia_hz"], parametros["apoyo"], parametros["altura_paso_m"]
        self.reloj += f * dt
        rapidez = abs(comando.vx) + abs(comando.vy) + 0.1 * abs(comando.giro)
        objetivo_act = min(1.0, rapidez / 0.03)
        self.actividad += min(1.0, 4 * dt) * (objetivo_act - self.actividad)
        z0 = -(comando.altura - 0.003)
        q = np.zeros(12)
        for i, pata in enumerate(("FL", "FR", "RL", "RR")):
            fase = (self.reloj + parametros["desfases"][i]) % 1.0
            self.fases[i] = fase
            xc, yc = CADERAS[pata]
            vxp, vyp = comando.vx - comando.giro * yc, comando.vy + comando.giro * xc
            lx = float(np.clip(vxp * apoyo / f, -PASO_MAX, PASO_MAX))
            ly = float(np.clip(vyp * apoyo / f, -PASO_MAX / 2, PASO_MAX / 2))
            if fase < apoyo:                                   # apoyo: el pie va de adelante hacia atrás a velocidad constante
                s = fase / apoyo
                dx, dy, dz = lx / 2 - lx * s, ly / 2 - ly * s, 0.0
                coxa_balanceo = -COXA_APOYO * math.sin(math.pi * s) ** 2
            else:                                              # vuelo: vuelve adelante con velocidad continua y se levanta
                s = (fase - apoyo) / (1 - apoyo)
                k = (1 - apoyo) / apoyo                        # empata la velocidad del apoyo en los extremos
                dx = hermite(-lx / 2, lx / 2, -lx * k, s)
                dy = hermite(-ly / 2, ly / 2, -ly * k, s)
                dz = h * math.sin(math.pi * s) ** 2
                coxa_balanceo = COXA_VUELO * math.sin(math.pi * s) ** 2
            t1, t2 = cinematica_inversa(X0 + dx, z0 + self.actividad * dz)
            lado = 1.0 if pata in ("FL", "RL") else -1.0       # coxa positiva = pata hacia afuera en ambos lados
            coxa = COXA0 + lado * math.atan2(dy, -z0) + self.actividad * coxa_balanceo
            q[3 * i:3 * i + 3] = (coxa, t1, t2)
        return q
