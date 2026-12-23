"""Traducción del teclado a comandos (fase 1). Solo lógica; la ventana que lee las teclas se elige en la fase 0.

    G / T / W     gateo / trote / galope (cambio progresivo, sin reiniciar)
    ↑ / ↓         avanzar / retroceder
    ← / →         girar a la izquierda / a la derecha
    ninguna       detener el desplazamiento (el robot sigue marcando el paso en su sitio)
    Combinaciones: ↑+← avanza girando a la izquierda, ↓+→ retrocede girando a la derecha, etc.

El teclado no mueve los motores: solo cambia el comando objetivo. El GestorComandos lo suaviza y lo recorta, y la
política decide cómo mover las patas.
"""
from __future__ import annotations

try:
    from .interfaz_comando import MARCHAS, Comando
except ImportError:                       # ejecutado como script
    from interfaz_comando import MARCHAS, Comando

TECLAS_MARCHA = {"g": "gateo", "t": "trote", "w": "galope"}


def comando_desde_teclas(pulsadas: set, marcha: str, altura: float = 0.20) -> tuple:
    """pulsadas: conjunto de teclas activas ('up', 'down', 'left', 'right', 'g', 't', 'w').
    Devuelve (comando objetivo, marcha vigente)."""
    for tecla, nombre in TECLAS_MARCHA.items():
        if tecla in pulsadas:
            marcha = nombre
    m = MARCHAS[marcha]
    vx = (m.vx_rango[1] if "up" in pulsadas else 0.0) + (m.vx_rango[0] if "down" in pulsadas else 0.0)
    giro = (m.giro_max if "left" in pulsadas else 0.0) - (m.giro_max if "right" in pulsadas else 0.0)
    return Comando(vx=vx, giro=giro, altura=altura, marcha=marcha), marcha
