"""Diapositiva editable: entregables del proyecto (9-dic-2026, nota 1 de las fotos).

Azul = software y documentación, rojo = algoritmos y robustez, verde = robot y caminatas.
Uso: python diapo_entregables_pptx.py Tesis_Presentacion_davidv.3.pptx Diapositiva_entregables.pptx
"""
import re
import sys

from lxml import etree
from pptx import Presentation
from pptx.dml.color import RGBColor
from pptx.enum.shapes import MSO_SHAPE, MSO_CONNECTOR
from pptx.enum.text import PP_ALIGN, MSO_ANCHOR
from pptx.oxml.ns import qn
from pptx.util import Emu, Pt

ORIGEN, SALIDA = sys.argv[1], sys.argv[2]

AZUL = RGBColor(0x00, 0x20, 0x60)       # simulación
AZUL_F = RGBColor(0xE8, 0xEE, 0xF8)
ROJO = RGBColor(0xB5, 0x22, 0x2B)       # redes y PPO
ROJO_F = RGBColor(0xFB, 0xEA, 0xEA)
VERDE = RGBColor(0x1E, 0x7B, 0x3C)      # robot real
VERDE_F = RGBColor(0xE7, 0xF4, 0xEA)
GRIS = RGBColor(0x55, 0x55, 0x55)
TXT = RGBColor(0x1E, 0x1E, 0x1E)
BLANCO = RGBColor(0xFF, 0xFF, 0xFF)
F = "Arial"


def I(v):
    return Emu(int(v * 914400))


prs = Presentation(ORIGEN)
lista = prs.slides._sldIdLst
for i, sld in reversed(list(enumerate(list(lista)))):
    if i != 27:
        prs.part.drop_rel(sld.get(qn("r:id")))
        lista.remove(sld)
slide = prs.slides[0]
for sh in list(slide.shapes):
    if sh.name not in ("Rectangle 7", "CuadroTexto 9", "CuadroTexto 10",
                       "Marcador de número de diapositiva 1"):
        sh._element.getparent().remove(sh._element)
for sh in slide.shapes:
    if sh.name == "CuadroTexto 9":
        sh.text_frame.paragraphs[0].runs[0].text = "Entregables"
        for r in sh.text_frame.paragraphs[0].runs[1:]:
            r.text = ""
    if sh.name == "CuadroTexto 10":
        sh.text_frame.paragraphs[0].runs[0].text = "Lo que entrega el proyecto, más allá del robot"
        sh.text_frame.paragraphs[0].alignment = PP_ALIGN.LEFT
        sh.width = I(9)
        sh.text_frame.paragraphs[0].runs[0].font.size = Pt(14)
        sh.text_frame.word_wrap = True
        sh.left, sh.top, sh.height = I(1.19), I(1.27), I(0.3)


def runs(p, texto, tam, color, negrita=False, cursiva=False):
    for trozo in re.split(r"([_^]\{[^}]*\})", texto):
        if not trozo:
            continue
        base = 0
        if trozo.startswith("_{"):
            trozo, base = trozo[2:-1], -25000
        elif trozo.startswith("^{"):
            trozo, base = trozo[2:-1], 30000
        r = p.add_run()
        r.text = trozo
        r.font.size, r.font.bold, r.font.italic, r.font.name = Pt(tam), negrita, cursiva, F
        r.font.color.rgb = color
        if base:
            r._r.get_or_add_rPr().set("baseline", str(base))


def forma(x, y, w, h, fondo=None, borde=None, tipo=MSO_SHAPE.ROUNDED_RECTANGLE, grosor=1.5, radio=0.12):
    s = slide.shapes.add_shape(tipo, I(x), I(y), I(w), I(h))
    s.shadow.inherit = False
    if fondo is None:
        s.fill.background()
    else:
        s.fill.solid()
        s.fill.fore_color.rgb = fondo
    if borde is None:
        s.line.fill.background()
    else:
        s.line.color.rgb = borde
        s.line.width = Pt(grosor)
    if tipo == MSO_SHAPE.ROUNDED_RECTANGLE:
        s.adjustments[0] = radio
    tf = s.text_frame
    tf.margin_left = tf.margin_right = I(0.05)
    tf.margin_top = tf.margin_bottom = I(0.02)
    tf.word_wrap = True
    tf.vertical_anchor = MSO_ANCHOR.MIDDLE
    return s


def bloque(x, y, w, h, titulo, lineas, color, fondo, tam=8.5):
    s = forma(x, y, w, h, fondo, color)
    tf = s.text_frame
    p = tf.paragraphs[0]
    p.alignment = PP_ALIGN.CENTER
    runs(p, titulo, 10, color, True)
    for l in lineas:
        p = tf.add_paragraph()
        p.alignment = PP_ALIGN.CENTER
        runs(p, l, tam, TXT)
    return s


def etiqueta(x, y, w, h, texto, color=GRIS, tam=8, alinear=PP_ALIGN.CENTER, fondo=None, cursiva=True):
    s = forma(x, y, w, h, fondo)
    p = s.text_frame.paragraphs[0]
    p.alignment = alinear
    runs(p, texto, tam, color, False, cursiva)
    return s


def linea(x1, y1, x2, y2, color, flecha=True, punteada=False, grosor=1.5):
    c = slide.shapes.add_connector(MSO_CONNECTOR.STRAIGHT, I(x1), I(y1), I(x2), I(y2))
    c.line.color.rgb = color
    c.line.width = Pt(grosor)
    ln = c.line._get_or_add_ln()
    if punteada:
        d = etree.SubElement(ln, qn("a:prstDash"))
        d.set("val", "dash")
    if flecha:
        t = etree.SubElement(ln, qn("a:tailEnd"))
        t.set("type", "triangle")
        t.set("w", "med")
        t.set("len", "med")
    return c


def recorrido(puntos, color, punteada=False):
    """Línea quebrada con flecha solo en el último tramo."""


FONDO_A = RGBColor(0xF7, 0xF8, 0xFC)

# leyenda
for k, (txt, col, fon) in enumerate((("Software y documentación", AZUL, AZUL_F),
                                     ("Algoritmos y robustez", ROJO, ROJO_F),
                                     ("Robot y caminatas", VERDE, VERDE_F))):
    x = 0.95 + k * 2.2
    forma(x, 1.66, 0.14, 0.14, fon, col, MSO_SHAPE.RECTANGLE, 1.0)
    etiqueta(x + 0.17, 1.62, 1.9, 0.22, txt, col, 8.5, PP_ALIGN.LEFT, cursiva=False)


def tarjeta(x, y, w, h, num, titulo, puntos, col, fon):
    forma(x, y, w, h, fon, col, grosor=1.5, radio=0.06)
    cab = forma(x, y, w, 0.42, col, None, radio=0.2)
    p = cab.text_frame.paragraphs[0]
    p.alignment = PP_ALIGN.LEFT
    cab.text_frame.margin_left = I(0.12)
    runs(p, f"{num}  ", 13, BLANCO, True)
    runs(p, titulo, 12, BLANCO, True)
    cuerpo = forma(x + 0.08, y + 0.5, w - 0.16, h - 0.56)
    tf = cuerpo.text_frame
    tf.vertical_anchor = MSO_ANCHOR.TOP
    for i, (clave, resto) in enumerate(puntos):
        p = tf.paragraphs[0] if i == 0 else tf.add_paragraph()
        p.alignment = PP_ALIGN.LEFT
        p.space_after = Pt(5)
        runs(p, "▪ ", 10, col, True)
        runs(p, clave, 10, col, True)
        runs(p, resto, 10, TXT)


W, H = 3.14, 2.42
X = [0.92, 0.92 + W + 0.12, 0.92 + 2 * (W + 0.12)]
Y = [1.95, 1.95 + H + 0.12]

tarjeta(X[0], Y[0], W, H, "1", "DOCUMENTACIÓN", [
    ("Documento de tesis ", "con el modelado, el entrenamiento y las pruebas"),
    ("Repositorio público en GitHub: ", "código, políticas entrenadas y guías para reproducir"),
    ("Diagramas ", "eléctrico, de firmware, del servo y del PPO"),
    ("Registro de experimentos ", "con datos, gráficas y videos"),
], AZUL, AZUL_F)

tarjeta(X[1], Y[0], W, H, "2", "INTERFAZ GRÁFICA", [
    ("Panel de control web ", "para elegir la marcha, iniciar y parar"),
    ("Modo simulado y modo robot real ", "en la misma página"),
    ("Sensores y 5 cámaras ", "en vivo, con grabación de cada caminata"),
    ("Código por secciones ", "para ver qué parte se ejecuta"),
], AZUL, AZUL_F)

tarjeta(X[2], Y[0], W, H, "3", "CAMINATAS", [
    ("Cuatro marchas: ", "gateo, paso (pace), trote y galope"),
    ("Políticas PPO ", "entrenadas en MuJoCo y ejecutadas en el robot real"),
    ("Pace v34: ", "100 % de episodios viables en simulación"),
    ("Posturas: ", "levantarse (98 %) y acostarse (100 %) en MuJoCo"),
], VERDE, VERDE_F)

tarjeta(X[0], Y[1], W, H, "4", "ALGORITMOS", [
    ("PPO residual: ", "la red corrige una marcha base"),
    ("Actor y crítico: ", "dos redes de 64 × 64 neuronas"),
    ("Función de recompensa ", "para avanzar estable y sin caer"),
    ("Modelo del servo ", "medido en el robot y usado en el simulador"),
], ROJO, ROJO_F)

tarjeta(X[1], Y[1], W, H, "5", "PLATAFORMA ROBUSTA", [
    ("Entrenada con perturbaciones: ", "retardo de 30 a 120 ms, zona muerta y ruido en sensores"),
    ("Cambio aleatorio ", "en cada episodio (torque de 0,9 a 1,2 N·m en posturas)"),
    ("Sim-to-real: ", "lo medido en el robot ajusta el simulador"),
    ("Protecciones ", "en el firmware: topes, ±45° y máx. 3° por orden"),
], ROJO, ROJO_F)

tarjeta(X[2], Y[1], W, H, "6", "ROBOT Y FIRMWARE", [
    ("Cuadrúpedo de 12 articulaciones ", "como sujeto de prueba del RL"),
    ("Firmware Arduino: ", "recibe órdenes, protege, ejecuta y mide"),
    ("Sensores: ", "potenciómetros, encoders y cámaras"),
    ("Simulación ", "en MuJoCo y en Gazebo con ROS 2"),
], VERDE, VERDE_F)

prs.save(SALIDA)
print(SALIDA)
