"""Pruebas de la interfaz de comando y del teclado.
Uso: python -m pytest 12_Proyecto_Multiagente/codigo/pruebas -q"""
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "comandos"))

from interfaz_comando import MARCHAS, Comando, GestorComandos, froude, interpolar_desfases  # noqa: E402
from teclado import comando_desde_teclas  # noqa: E402


def test_froude():
    assert abs(froude(1.0, 1.0) - 1 / 9.81) < 1e-9


def test_recorte_por_marcha():
    c = Comando(vx=5.0, giro=-9.0, marcha="gateo").recortado()
    assert c.vx == MARCHAS["gateo"].vx_rango[1]
    assert c.giro == -MARCHAS["gateo"].giro_max


def test_suavizado_sin_saltos():
    g = GestorComandos(alfa=0.1)
    c1 = g.actualizar(Comando(vx=0.3, marcha="trote"))
    assert 0 < c1.vx < 0.05                       # no salta de golpe a 0,3
    for _ in range(200):
        c = g.actualizar(Comando(vx=0.3, marcha="trote"))
    assert abs(c.vx - 0.3) < 1e-3


def test_transicion_progresiva_de_marcha():
    g = GestorComandos(dt=0.02, t_transicion=1.0)
    g.actualizar(Comando(marcha="trote"))
    p = g.parametros_marcha()
    assert p["transicion"] and MARCHAS["gateo"].frecuencia_hz < p["frecuencia_hz"] < MARCHAS["trote"].frecuencia_hz
    for _ in range(60):
        g.actualizar(Comando(marcha="trote"))
    assert not g.parametros_marcha()["transicion"]
    assert g.parametros_marcha()["desfases"] == MARCHAS["trote"].desfases


def test_desfases_camino_corto():
    assert interpolar_desfases((0.9,), (0.1,), 0.5)[0] in (0.0, 1.0) or abs(interpolar_desfases((0.9,), (0.1,), 0.5)[0]) < 1e-9


def test_teclado():
    c, m = comando_desde_teclas({"up", "left", "t"}, "gateo")
    assert m == "trote" and c.vx > 0 and c.giro > 0
    c, m = comando_desde_teclas(set(), m)
    assert c.vx == 0 and c.giro == 0 and m == "trote"
    c, _ = comando_desde_teclas({"left"}, "trote")           # la dirección sola no hace nada (como un carro)
    assert c.vx == 0 and c.giro == 0
    c, _ = comando_desde_teclas({"down", "left"}, "trote")   # en reversa el giro cambia de signo
    assert c.vx < 0 and c.giro < 0
    c, _ = comando_desde_teclas({"up", "down"}, "trote")     # se cancelan parcialmente, sin error
    assert c.vx == MARCHAS["trote"].vx_rango[1] + MARCHAS["trote"].vx_rango[0]
