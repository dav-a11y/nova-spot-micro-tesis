"""Diapositiva editable: diagrama de flujo de la arquitectura completa de aprendizaje.

Sim-to-real (modelo del robot) -> entrenamiento PPO residual con actor y crítico en MuJoCo
-> ejecución del actor en el robot real -> ciclo de mejora. Usa la plantilla del usuario.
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
    if sh.name == "CuadroTexto 10":
        sh.text_frame.paragraphs[0].runs[0].text = "Cómo aprende el robot: el actor decide, el crítico lo califica al entrenar"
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
    for i in range(len(puntos) - 1):
        (x1, y1), (x2, y2) = puntos[i], puntos[i + 1]
        linea(x1, y1, x2, y2, color, i == len(puntos) - 2, punteada)


# Cuerpo del diagrama de flujo (versión 4): preparación arriba, bloque de entrenamiento que contiene
# "practicar" y "aprender", y robot real a la derecha con solo el actor.

def nodo(tipo, cx, y, w, h, principal, detalle, color, fondo, tam=9):
    formas = {"p": MSO_SHAPE.FLOWCHART_PROCESS, "d": MSO_SHAPE.FLOWCHART_DECISION,
              "t": MSO_SHAPE.FLOWCHART_TERMINATOR}
    s = forma(cx - w / 2, y, w, h, fondo, color, formas[tipo])
    tf = s.text_frame
    tf.margin_left = tf.margin_right = I(0.0 if tipo == "d" else 0.05)
    tf.margin_top = tf.margin_bottom = I(0.0)
    p = tf.paragraphs[0]
    p.alignment = PP_ALIGN.CENTER
    runs(p, principal, tam, TXT if tipo == "p" else color, True)
    if detalle:
        p = tf.add_paragraph()
        p.alignment = PP_ALIGN.CENTER
        runs(p, detalle, tam - 1.5, GRIS)
    return dict(cx=cx, top=y, bot=y + h, mid=y + h / 2, izq=cx - w / 2, der=cx + w / 2)


def si_no(x, y, texto):
    etiqueta(x, y, 0.3, 0.2, texto, GRIS, 8, PP_ALIGN.CENTER, cursiva=False)


def marco(x, y, w, h, texto, color, fondo=None, tam=8.5, negrita=True):
    s = forma(x, y, w, h, fondo, color, grosor=1.0, radio=0.03)
    etree.SubElement(s.line._get_or_add_ln(), qn("a:prstDash")).set("val", "dash")
    e = etiqueta(x + 0.05, y + 0.01, w - 0.1, 0.21, texto, color, tam, PP_ALIGN.LEFT, cursiva=False)
    e.text_frame.paragraphs[0].runs[0].font.bold = negrita


def union(x, y):
    forma(x - 0.045, y - 0.045, 0.09, 0.09, GRIS, None, MSO_SHAPE.OVAL)


# =============================================================== 1. preparar (fila superior)
YR = 1.66
r1 = nodo("t", 1.45, YR + 0.07, 1.0, 0.28, "Inicio", None, AZUL, AZUL_F)
r2 = nodo("p", 3.3, YR, 2.2, 0.42, "Crear el simulador", "medidas y motores como los del robot", AZUL, AZUL_F)
r3 = nodo("p", 6.0, YR, 2.75, 0.42, "Crear el actor y el crítico",
          "actor: decide la corrección · crítico: la califica", ROJO, ROJO_F)
linea(r1["der"], r2["mid"], r2["izq"], r2["mid"], AZUL)
linea(r2["der"], r2["mid"], r3["izq"], r3["mid"], AZUL)

# =============================================================== 2. entrenamiento
marco(0.92, 2.2, 6.98, 4.52, "ENTRENAMIENTO EN SIMULACIÓN · se repite hasta que el actor sea confiable",
      AZUL, RGBColor(0xF7, 0xF8, 0xFC))
marco(0.98, 2.62, 2.79, 4.04, "Practicar · repetir 2048 pasos", AZUL, RGBColor(0xEE, 0xF2, 0xFA), 8)
marco(3.93, 2.62, 3.91, 4.04, "Aprender · el crítico califica al actor", ROJO, RGBColor(0xFC, 0xF1, 0xF1), 8)

C1, W1 = 2.2, 2.1
a1 = nodo("p", C1, 2.95, W1, 0.36, "Leer entradas", "ángulos y momento del paso", AZUL, AZUL_F)
a2 = nodo("p", C1, 3.44, W1, 0.36, "Actor decide", "la corrección, probando un poco", ROJO, ROJO_F)
a3 = nodo("p", C1, 3.93, W1, 0.34, "Sumar a la marcha base", None, AZUL, AZUL_F)
a4 = nodo("p", C1, 4.4, W1, 0.36, "Simular el paso", "y dar premio o castigo", AZUL, AZUL_F)
a5 = nodo("d", C1, 4.9, 1.5, 0.48, "¿Se cayó?", None, AZUL, AZUL_F)
a5s = nodo("p", 3.33, 4.95, 0.66, 0.38, "Reiniciar", "el episodio", AZUL, BLANCO, 8)
j1 = 5.55
a6 = nodo("d", C1, 5.7, 1.5, 0.5, "¿2048 pasos?", None, AZUL, AZUL_F)
for a, b in ((a1, a2), (a2, a3), (a3, a4), (a4, a5)):
    linea(C1, a["bot"], C1, b["top"], AZUL)
linea(a5["der"], a5["mid"], a5s["izq"], a5["mid"], AZUL)
si_no(a5["der"] - 0.3, a5["mid"] - 0.26, "Sí")
linea(C1, a5["bot"], C1, j1, AZUL, flecha=False)
si_no(C1 + 0.02, a5["bot"] - 0.04, "No")
recorrido([(a5s["cx"], a5s["bot"]), (a5s["cx"], j1), (C1, j1)], AZUL)
union(C1, j1)
linea(C1, j1, C1, a6["top"], AZUL)
recorrido([(a6["izq"], a6["mid"]), (1.06, a6["mid"]), (1.06, a1["mid"]), (a1["izq"], a1["mid"])], AZUL)
si_no(1.08, a6["mid"] - 0.22, "No")

C2, W2 = 5.88, 2.3
b1 = nodo("p", C2, 2.92, W2, 0.36, "Crítico predice", "¿cuánto premio esperaba?", ROJO, ROJO_F)
b2 = nodo("p", C2, 3.38, W2, 0.36, "Comparar con el premio real", "el que llegó al practicar", ROJO, ROJO_F)
b3 = nodo("d", C2, 3.85, 1.6, 0.5, "¿Fue mejor?", None, ROJO, ROJO_F)
b3s = nodo("p", 7.22, 3.87, 0.8, 0.46, "Más probable", "repetirla", ROJO, BLANCO, 8)
b3n = nodo("p", 4.46, 3.87, 0.82, 0.46, "Menos probable", "evitarla", ROJO, BLANCO, 8)
j2 = 4.5
b4 = nodo("p", C2, 4.62, W2, 0.36, "Actor aprende poco a poco", None, ROJO, ROJO_F)
b5 = nodo("p", C2, 5.08, W2, 0.36, "Crítico aprende", "a calificar mejor", ROJO, ROJO_F)
b6 = nodo("d", C2, 5.55, 1.75, 0.54, "¿Confiable?", "no cae · avanza", ROJO, ROJO_F, 8.5)
b7 = nodo("p", C2, 6.2, W2, 0.36, "Guardar solo el actor", "el crítico ya no se necesita", ROJO, ROJO_F)

# practicar -> aprender
recorrido([(a6["der"], a6["mid"]), (3.85, a6["mid"]), (3.85, b1["mid"]), (b1["izq"], b1["mid"])], AZUL)
si_no(a6["der"] - 0.1, a6["mid"] - 0.22, "Sí")
linea(C2, b1["bot"], C2, b2["top"], ROJO)
linea(C2, b2["bot"], C2, b3["top"], ROJO)
linea(b3["der"], b3["mid"], b3s["izq"], b3["mid"], ROJO)
si_no(b3["der"] - 0.08, b3["mid"] - 0.23, "Sí")
linea(b3["izq"], b3["mid"], b3n["der"], b3["mid"], ROJO)
si_no(b3["izq"] - 0.22, b3["mid"] - 0.23, "No")
recorrido([(b3s["cx"], b3s["bot"]), (b3s["cx"], j2), (C2, j2)], ROJO)
recorrido([(b3n["cx"], b3n["bot"]), (b3n["cx"], j2), (C2, j2)], ROJO)
union(C2, j2)
linea(C2, j2, C2, b4["top"], ROJO)
linea(C2, b4["bot"], C2, b5["top"], ROJO)
linea(C2, b5["bot"], C2, b6["top"], ROJO)
linea(C2, b6["bot"], C2, b7["top"], ROJO)
si_no(C2 + 0.02, b6["bot"] - 0.04, "Sí")

# entrada al entrenamiento y regreso cuando el actor no es confiable (se unen antes de practicar)
YE = 2.5
recorrido([(r3["cx"], r3["bot"]), (r3["cx"], YE), (C1, YE), (C1, a1["top"])], AZUL)
recorrido([(b6["der"], b6["mid"]), (7.76, b6["mid"]), (7.76, YE), (r3["cx"], YE)], ROJO)
union(r3["cx"], YE)
si_no(b6["der"] - 0.05, b6["mid"] - 0.24, "No")

# =============================================================== 3. robot real
marco(8.04, 1.62, 2.5, 5.1, "ROBOT REAL · solo el actor", VERDE, RGBColor(0xF4, 0xF9, 0xF5))
C3, W3 = 9.29, 2.2
c1 = nodo("p", C3, 1.95, W3, 0.38, "Cargar el actor", "aquí ya no aprende: solo decide", VERDE, VERDE_F)
marco(8.1, 2.45, 2.38, 2.84, "Repetir cada 30 ms", VERDE, None, 8, False)
c2 = nodo("p", C3, 2.7, W3, 0.32, "Leer sensores", None, VERDE, VERDE_F)
c3 = nodo("p", C3, 3.14, W3, 0.36, "Actor decide la corrección", "con lo aprendido, sin azar", ROJO, ROJO_F)
c4 = nodo("p", C3, 3.62, W3, 0.36, "Sumar a la marcha base", "y respetar los límites", VERDE, VERDE_F)
c5 = nodo("p", C3, 4.1, W3, 0.32, "Mover los 12 motores", None, VERDE, VERDE_F)
c6 = nodo("d", C3, 4.55, 1.8, 0.5, "¿Terminó la", "caminata?", VERDE, VERDE_F, 8.5)
c7 = nodo("p", C3, 5.45, W3, 0.36, "Comparar con la marcha base", None, VERDE, VERDE_F)
c8 = nodo("d", C3, 5.93, 1.7, 0.48, "¿Mejoró?", None, VERDE, VERDE_F)
fin = nodo("t", C3, 6.48, 1.1, 0.2, "Fin", None, VERDE, VERDE_F, 8.5)
recorrido([(b7["der"], b7["mid"]), (7.97, b7["mid"]), (7.97, c1["mid"]), (c1["izq"], c1["mid"])], ROJO)
for a, b in ((c1, c2), (c2, c3), (c3, c4), (c4, c5), (c5, c6), (c6, c7), (c7, c8), (c8, fin)):
    linea(C3, a["bot"], C3, b["top"], VERDE)
si_no(C3 + 0.02, c6["bot"] - 0.04, "Sí")
si_no(C3 + 0.45, c8["bot"] - 0.1, "Sí")
recorrido([(c6["izq"], c6["mid"]), (8.2, c6["mid"]), (8.2, c2["mid"]), (c2["izq"], c2["mid"])], VERDE)
si_no(8.22, c6["mid"] - 0.22, "No")
# no mejoró: medir motores y ajustar el simulador (sim-to-real)
recorrido([(c8["izq"], c8["mid"]), (8.15, c8["mid"]), (8.15, 6.86), (0.86, 6.86), (0.86, 2.12),
           (r2["cx"], 2.12), (r2["cx"], r2["bot"])], VERDE, punteada=True)
si_no(8.17, c8["mid"] - 0.24, "No")
etiqueta(1.2, 6.75, 6.6, 0.22,
         "No mejoró: se miden los motores en el robot, se ajusta el simulador y se vuelve a entrenar (sim-to-real)",
         VERDE, 8.5, PP_ALIGN.CENTER, fondo=BLANCO)

prs.save(SALIDA)
print(SALIDA)
