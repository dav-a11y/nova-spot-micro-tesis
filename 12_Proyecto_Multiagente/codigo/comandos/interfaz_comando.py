"""Interfaz de comando común del proyecto multiagente (23-dic-2026).

El comando es el "idioma" entre quien decide (teclado hoy, navegación mañana) y la locomoción, que es una política
MAPPO con un agente por pata. Tiene siempre el mismo formato, venga de donde venga:

    Comando(vx, vy, giro, altura, marcha)

- Velocidades en m/s y rad/s; la altura del cuerpo en m.
- La marcha no es un vector [1,0,0]: se describe por **fases**, es decir, la frecuencia del paso y el desfase de cada
  pata. Así una transición entre marchas desliza los desfases de una a otra, con sentido físico (ver Walk These Ways,
  Margolis y Agrawal, CoRL 2022).
- Cada marcha tiene su rango de velocidad. El número de Froude, Fr = v² / (g·L), se usa para analizar y validar esos
  rangos (Fu et al., CoRL 2021), no para cambiar de marcha.
- El gestor suaviza los comandos con u_t = u_{t-1} + α (u_objetivo − u_{t-1}), para que el robot no gire ni acelere
  de golpe.
"""
from __future__ import annotations

import math
from dataclasses import dataclass, replace

G = 9.81
# Longitud característica del Nova: altura de la cadera de pie, medida en MuJoCo (nova_sm3_real.xml): 0,23 m.
LONGITUD_PIERNA_NOVA_M = 0.23
PATAS = ("FL", "FR", "RL", "RR")            # delantera izq., delantera der., trasera izq., trasera der.


@dataclass(frozen=True)
class Marcha:
    nombre: str
    frecuencia_hz: float                    # pasos por segundo de cada pata
    desfases: tuple                         # fase de cada pata (FL, FR, RL, RR) en fracción de ciclo, 0–1
    apoyo: float                            # fracción del ciclo con la pata en el suelo
    altura_paso_m: float
    vx_rango: tuple                         # (mín, máx) m/s; a calibrar en la fase 2 con el robot simulado
    giro_max: float                         # rad/s


# Desfases clásicos de cada marcha (Hildebrand); las velocidades son iniciales y se calibran en la fase 2.
# Alturas de paso ×1,5 (23-dic): con el levantamiento suave sin² el pie despega menos tiempo y se arrastraba.
# Giro como un carro (23-dic, pedido del usuario): solo se gira mientras se avanza o retrocede; giro_max es el giro
# a la velocidad máxima de la marcha.
MARCHAS = {
    "gateo": Marcha("gateo", 1.0, (0.0, 0.5, 0.75, 0.25), 0.75, 0.045, (-0.10, 0.15), 0.4),
    "trote": Marcha("trote", 2.0, (0.0, 0.5, 0.5, 0.0), 0.5, 0.06, (-0.15, 0.30), 0.6),
    "galope": Marcha("galope", 2.5, (0.0, 0.1, 0.6, 0.7), 0.4, 0.075, (0.0, 0.45), 0.5),
}


def froude(v: float, longitud: float = LONGITUD_PIERNA_NOVA_M) -> float:
    """Número de Froude Fr = v² / (g·L)."""
    return v * v / (G * longitud)


@dataclass(frozen=True)
class Comando:
    vx: float = 0.0          # adelante (+) / atrás (−), m/s
    vy: float = 0.0          # lateral, izquierda (+), m/s
    giro: float = 0.0        # velocidad de giro, izquierda (+), rad/s
    altura: float = 0.20     # altura del cuerpo, m
    marcha: str = "gateo"

    def recortado(self) -> "Comando":
        """Lleva el comando a los rangos de su marcha (los mismos con que se entrenará la locomoción)."""
        m = MARCHAS[self.marcha]
        lim_lat = 0.5 * max(abs(m.vx_rango[0]), abs(m.vx_rango[1]))
        return replace(self, vx=min(max(self.vx, m.vx_rango[0]), m.vx_rango[1]),
                       vy=min(max(self.vy, -lim_lat), lim_lat),
                       giro=min(max(self.giro, -m.giro_max), m.giro_max),
                       altura=min(max(self.altura, 0.12), 0.24))


def interpolar_desfases(a: tuple, b: tuple, s: float) -> tuple:
    """Desfases intermedios entre dos marchas (s = 0 → a, s = 1 → b), por el camino más corto del círculo."""
    salida = []
    for fa, fb in zip(a, b):
        d = ((fb - fa + 0.5) % 1.0) - 0.5
        salida.append((fa + s * d) % 1.0)
    return tuple(salida)


class GestorComandos:
    """Recibe comandos objetivo (del teclado o de la navegación) y entrega comandos suavizados y dentro de rango.

    Cambiar de marcha no reinicia nada: los desfases y la frecuencia se deslizan durante `t_transicion` segundos.
    """

    def __init__(self, dt: float = 0.02, alfa: float = 0.08, t_transicion: float = 1.0):
        self.dt, self.alfa, self.t_transicion = dt, alfa, t_transicion
        self.actual = Comando()
        self.marcha_origen = self.marcha_destino = self.actual.marcha
        self.progreso = 1.0                  # 1 = transición terminada

    def actualizar(self, objetivo: Comando) -> Comando:
        objetivo = objetivo.recortado()
        if objetivo.marcha != self.marcha_destino:
            self.marcha_origen, self.marcha_destino, self.progreso = self.marcha_destino, objetivo.marcha, 0.0
        self.progreso = min(1.0, self.progreso + self.dt / self.t_transicion)
        a = self.alfa
        self.actual = Comando(vx=self.actual.vx + a * (objetivo.vx - self.actual.vx),
                              vy=self.actual.vy + a * (objetivo.vy - self.actual.vy),
                              giro=self.actual.giro + a * (objetivo.giro - self.actual.giro),
                              altura=self.actual.altura + a * (objetivo.altura - self.actual.altura),
                              marcha=self.marcha_destino).recortado()
        return self.actual

    def parametros_marcha(self) -> dict:
        """Frecuencia, desfases, apoyo y altura del paso vigentes (interpolados durante una transición)."""
        o, d, s = MARCHAS[self.marcha_origen], MARCHAS[self.marcha_destino], self.progreso
        return dict(frecuencia_hz=o.frecuencia_hz + s * (d.frecuencia_hz - o.frecuencia_hz),
                    desfases=interpolar_desfases(o.desfases, d.desfases, s),
                    apoyo=o.apoyo + s * (d.apoyo - o.apoyo),
                    altura_paso_m=o.altura_paso_m + s * (d.altura_paso_m - o.altura_paso_m),
                    transicion=s < 1.0)

    def vector_politica(self) -> list:
        """Lo que recibe la política de locomoción: comando + reloj de marcha (sin y cos de la fase se agregan por pata)."""
        p = self.parametros_marcha()
        c = self.actual
        return [c.vx, c.vy, c.giro, c.altura, p["frecuencia_hz"], p["apoyo"], p["altura_paso_m"], *p["desfases"]]


def froude_por_marcha(longitud: float = LONGITUD_PIERNA_NOVA_M) -> dict:
    """Froude de la velocidad máxima de cada marcha (para validar los rangos en el informe)."""
    return {n: round(froude(m.vx_rango[1], longitud), 4) for n, m in MARCHAS.items()}


if __name__ == "__main__":
    print("Froude a velocidad máxima por marcha:", froude_por_marcha())
    g = GestorComandos()
    for k in range(100):
        c = g.actualizar(Comando(vx=0.3, giro=0.3, marcha="trote" if k > 20 else "gateo"))
    print("comando suavizado:", c)
    print("marcha:", {k: (round(v, 3) if isinstance(v, float) else v) for k, v in g.parametros_marcha().items()})
    print("radio de giro aproximado:", round(c.vx / c.giro, 2) if c.giro else math.inf, "m")
