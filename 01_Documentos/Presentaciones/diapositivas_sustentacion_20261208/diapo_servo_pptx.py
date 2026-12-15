"""Diapositiva editable: diagrama de flujo del modelo del servo (entrenar_ppo_real.py, NovaRealEnv.step).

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
        sh.text_frame.paragraphs[0].runs[0].text = "Modelo del servo: cómo el simulador hace que cada motor responda como uno real"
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


# Cuerpo: lo que hace NovaRealEnv.step con la orden de cada motor, en el orden del código, y de dónde salen
# los números (actualizar_modelo_real.py, actuadores_trote_articulacion.json, nova_sm3_real.xml).

marco(0.92, 1.68, 8.65, 4.72, "CADA 30 ms, PARA CADA UNO DE LOS 12 MOTORES · dentro del simulador",
      AZUL, RGBColor(0xF7, 0xF8, 0xFC))

# ------------------------------------------------ columna 1: la orden se transforma como en el servo real
C1, W1, CS1 = 2.45, 2.3, 4.55
a0 = nodo("t", C1, 2.0, 1.9, 0.3, "Llega la orden", None, ROJO, ROJO_F)
a1 = nodo("p", C1, 2.42, W1, 0.42, "Orden pedida", "marcha base + corrección del actor", ROJO, ROJO_F)
a2 = nodo("d", C1, 2.97, 2.45, 0.58, "¿Salta más de 3°?", None, AZUL, AZUL_F, 8.5)
a2s = nodo("p", CS1, 3.03, 1.3, 0.46, "Recortar a 3°", "igual que el firmware", VERDE, BLANCO, 8)
j1 = 3.7
a3 = nodo("p", C1, 3.82, W1, 0.46, "Ganancia del servo", "se mueve ×1,0–1,4 de lo pedido", AZUL, AZUL_F)
a4 = nodo("d", C1, 4.41, 2.1, 0.62, "¿Cambia menos", "de 0,42°?", AZUL, AZUL_F, 8.5)
a4s = nodo("p", CS1, 4.47, 1.3, 0.5, "Se queda quieto", "holgura de engranajes", AZUL, BLANCO, 8)
j2 = 5.17
a5 = nodo("p", C1, 5.29, W1, 0.46, "Guardar en la fila", "la orden espera su turno", AZUL, AZUL_F)

linea(C1, a0["bot"], C1, a1["top"], ROJO)
linea(C1, a1["bot"], C1, a2["top"], AZUL)
linea(a2["der"], a2["mid"], a2s["izq"], a2["mid"], AZUL)
si_no(a2["der"] - 0.05, a2["mid"] - 0.24, "Sí")
linea(C1, a2["bot"], C1, j1, AZUL, flecha=False)
si_no(C1 + 0.02, a2["bot"] - 0.04, "No")
recorrido([(a2s["cx"], a2s["bot"]), (a2s["cx"], j1), (C1, j1)], AZUL)
union(C1, j1)
linea(C1, j1, C1, a3["top"], AZUL)
linea(C1, a3["bot"], C1, a4["top"], AZUL)
linea(a4["der"], a4["mid"], a4s["izq"], a4["mid"], AZUL)
si_no(a4["der"] - 0.05, a4["mid"] - 0.24, "Sí")
linea(C1, a4["bot"], C1, j2, AZUL, flecha=False)
si_no(C1 + 0.02, a4["bot"] - 0.04, "No")
recorrido([(a4s["cx"], a4s["bot"]), (a4s["cx"], j2), (C1, j2)], AZUL)
union(C1, j2)
linea(C1, j2, C1, a5["top"], AZUL)

# ------------------------------------------------ columna 2: retardo, topes, motor y sensor
C2, W2, CS2 = 6.75, 2.3, 8.75
b1 = nodo("d", C2, 2.0, 2.0, 0.64, "¿Ya es su turno?", "esperó 1 a 4 pasos", AZUL, AZUL_F, 8.5)
b1s = nodo("p", CS2, 2.09, 1.4, 0.46, "Sigue la orden vieja", "retardo 30–120 ms", AZUL, BLANCO, 8)
b2 = nodo("p", C2, 2.82, W2, 0.38, "Sale la orden más antigua", None, AZUL, AZUL_F)
b3 = nodo("d", C2, 3.35, 1.75, 0.58, "¿Pasa el tope?", None, AZUL, AZUL_F, 8.5)
b3s = nodo("p", CS2, 3.41, 1.4, 0.46, "Recortar al tope", "rango de la articulación", AZUL, BLANCO, 8)
j3 = 4.08
b4 = nodo("p", C2, 4.2, W2, 0.46, "Motor de posición", "empuja como resorte con freno", AZUL, AZUL_F)
b5 = nodo("p", C2, 4.78, W2, 0.46, "Mover la pata", "fricción, inercia y peso", AZUL, AZUL_F)
b6 = nodo("p", C2, 5.36, W2, 0.46, "Leer el sensor", "con ruido de 1° y desfase", AZUL, AZUL_F)
b7 = nodo("t", C2, 5.94, 1.9, 0.3, "Entradas del actor", None, ROJO, ROJO_F)

# fila de espera (col. 1) -> turno (col. 2)
recorrido([(a5["der"], a5["mid"]), (5.3, a5["mid"]), (5.3, b1["mid"]), (b1["izq"], b1["mid"])], AZUL)
linea(b1["der"], b1["mid"], b1s["izq"], b1["mid"], AZUL)
si_no(b1["der"] - 0.05, b1["mid"] - 0.24, "No")
linea(C2, b1["bot"], C2, b2["top"], AZUL)
si_no(C2 + 0.02, b1["bot"] - 0.04, "Sí")
linea(C2, b2["bot"], C2, b3["top"], AZUL)
linea(b3["der"], b3["mid"], b3s["izq"], b3["mid"], AZUL)
si_no(b3["der"] - 0.05, b3["mid"] - 0.24, "Sí")
linea(C2, b3["bot"], C2, j3, AZUL, flecha=False)
si_no(C2 + 0.02, b3["bot"] - 0.04, "No")
recorrido([(b3s["cx"], b3s["bot"]), (b3s["cx"], j3), (C2, j3)], AZUL)
union(C2, j3)
linea(C2, j3, C2, b4["top"], AZUL)
linea(C2, b4["bot"], C2, b5["top"], AZUL)
linea(C2, b5["bot"], C2, b6["top"], AZUL)
linea(C2, b6["bot"], C2, b7["top"], ROJO)
# la orden vieja sigue mandando al motor
recorrido([(b1s["cx"], b1s["bot"]), (b1s["cx"], 2.72), (9.55, 2.72), (9.55, 4.43), (b4["der"], 4.43)], AZUL)
# el siguiente paso vuelve a empezar
recorrido([(b7["izq"], b7["mid"]), (1.06, b7["mid"]), (1.06, a0["mid"]), (a0["izq"], a0["mid"])], ROJO, True)
etiqueta(1.12, 5.83, 1.6, 0.2, "siguiente paso", ROJO, 8, PP_ALIGN.LEFT)

# ------------------------------------------------ derecha: de dónde salen los números
XD, WD = 9.8, 3.05
bloque(XD, 1.68, WD, 2.42, "MEDIDO EN EL ROBOT REAL", [
    "Retardo: escalones y caminatas → 66–99 ms",
    "Holgura: subida ≠ bajada (0,6–1,1°) → la mitad es la zona muerta",
    "Ganancia: cámara y sensores → ×1,04–1,36",
    "Límite de 3° por orden: firmware",
    "Topes: barrido del rango ±40°",
], VERDE, VERDE_F, 8.5)
bloque(XD, 4.22, WD, 1.6, "CAMBIA EN CADA EPISODIO", [
    "Retardo al azar: 1 a 4 turnos",
    "Ganancia ±5 % en cada servo",
    "Desfase del sensor ±1°",
    "→ el actor no depende de un servo exacto",
], AZUL, AZUL_F, 8.5)
etiqueta(0.92, 6.42, 8.65, 0.25, "No está en el firmware: vive en el simulador para que el actor practique con motores como los reales",
         ROJO, 8.5, PP_ALIGN.CENTER)

prs.save(SALIDA)
print(SALIDA)
