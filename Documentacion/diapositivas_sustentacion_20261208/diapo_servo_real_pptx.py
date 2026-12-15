"""Diapositiva editable: cómo se modela el servo real (identificación en el robot y uso en ejecutar_politica_robot.py).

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
        sh.text_frame.paragraphs[0].runs[0].text = "Modelo del servo real: medirlo en el robot y usarlo al moverlo"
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


# Parte 1: identificar_sistema_robot.py + analizar_identificacion.py + actualizar_modelo_real.py.
# Parte 2: ejecutar_politica_robot.py (lectura de sensores con respaldo y estimación con el retardo del servo).

def bus(puntos, color):
    recorrido(puntos, color)


# ================================================= 1. medir el servo real
marco(0.92, 1.68, 5.78, 4.8, "1 · MEDIR EL SERVO REAL · una vez, robot suspendido", VERDE, RGBColor(0xF4, 0xF9, 0xF5))
C1, W1, CS1, WS1 = 2.55, 2.6, 5.3, 2.0
l0 = nodo("t", C1, 2.02, 1.7, 0.28, "Inicio", None, VERDE, VERDE_F)
l1 = nodo("p", C1, 2.42, W1, 0.44, "Mover una sola articulación", "escalones ±1, 2, 6, 12° · ondas 0,5–2 Hz", VERDE, VERDE_F)
l2 = nodo("p", C1, 2.98, W1, 0.44, "Leer su sensor cada paso", "potenciómetro o encoder → grados", VERDE, VERDE_F)
l3 = nodo("d", C1, 3.55, 2.55, 0.56, "¿Responde al instante?", None, VERDE, VERDE_F, 8.5)
l3s = nodo("p", CS1, 3.58, WS1, 0.5, "Tiene retardo: 66–99 ms", "correr la orden hasta que coincida", VERDE, BLANCO, 8)
j1 = 4.25
l4 = nodo("d", C1, 4.37, 2.55, 0.56, "¿Sube igual que baja?", None, VERDE, VERDE_F, 8.5)
l4s = nodo("p", CS1, 4.4, WS1, 0.5, "Tiene histéresis: 0,6–1,1°", "zona muerta = la mitad → 0,42°", VERDE, BLANCO, 8)
j2 = 5.07
l5 = nodo("d", C1, 5.19, 2.55, 0.56, "¿Se mueve lo pedido?", None, VERDE, VERDE_F, 8.5)
l5s = nodo("p", CS1, 5.22, WS1, 0.5, "Tiene ganancia: ×1,04–1,36", "medida con la cámara", VERDE, BLANCO, 8)
j3 = 5.89
l6 = nodo("p", C1, 6.0, W1, 0.4, "Guardar el modelo del servo", "lo usan el simulador y el robot", AZUL, AZUL_F)

linea(C1, l0["bot"], C1, l1["top"], VERDE)
linea(C1, l1["bot"], C1, l2["top"], VERDE)
linea(C1, l2["bot"], C1, l3["top"], VERDE)
for d, s, j in ((l3, l3s, j1), (l4, l4s, j2), (l5, l5s, j3)):
    linea(d["der"], d["mid"], s["izq"], d["mid"], VERDE)
    si_no(d["der"] - 0.05, d["mid"] - 0.24, "No")
    linea(C1, d["bot"], C1, j, VERDE, flecha=False)
    si_no(C1 + 0.02, d["bot"] - 0.04, "Sí")
    recorrido([(s["cx"], s["bot"]), (s["cx"], j), (C1, j)], VERDE)
    union(C1, j)
linea(C1, j1, C1, l4["top"], VERDE)
linea(C1, j2, C1, l5["top"], VERDE)
linea(C1, j3, C1, l6["top"], AZUL)

# ================================================= 2. usarlo al mover el robot
marco(6.85, 1.68, 6.0, 4.8, "2 · USAR EL MODELO AL MOVER EL ROBOT · cada 30 ms", VERDE, RGBColor(0xF4, 0xF9, 0xF5))
C2, W2, CS2, WS2, XB = 8.6, 2.5, 11.1, 1.9, 12.4
r0 = nodo("t", C2, 2.02, 1.7, 0.28, "Cada 30 ms", None, VERDE, VERDE_F)
r1 = nodo("p", C2, 2.42, W2, 0.4, "Leer los sensores", "el Arduino envía las cuentas", VERDE, VERDE_F)
r2 = nodo("d", C2, 2.95, 2.3, 0.56, "¿Lectura válida?", "30–950 cuentas", VERDE, VERDE_F, 8.5)
r2s = nodo("p", CS2, 3.03, WS2, 0.4, "Usar la lectura", None, VERDE, BLANCO, 8)
r3 = nodo("d", C2, 3.63, 2.3, 0.56, "¿Se perdió hace", "5 pasos o menos?", VERDE, VERDE_F, 8.5)
r3s = nodo("p", CS2, 3.71, WS2, 0.4, "Usar el último valor bueno", None, VERDE, BLANCO, 8)
r4 = nodo("d", C2, 4.31, 2.3, 0.56, "¿Hay encoder", "de respaldo?", VERDE, VERDE_F, 8.5)
r4s = nodo("p", CS2, 4.39, WS2, 0.4, "Usar el encoder", None, VERDE, BLANCO, 8)
r5 = nodo("p", C2, 5.0, W2, 0.46, "Estimar con el modelo del servo", "llegó a la orden de hace 3 pasos (87 ms)",
          AZUL, AZUL_F)
r6 = nodo("p", C2, 5.6, W2, 0.44, "Pasar a grados de servo", "÷ cuentas por grado · signo · deriva", VERDE, VERDE_F)
r7 = nodo("t", C2, 6.12, 1.9, 0.26, "Entradas del actor", None, ROJO, ROJO_F)

linea(C2, r0["bot"], C2, r1["top"], VERDE)
linea(C2, r1["bot"], C2, r2["top"], VERDE)
for d, s, sig in ((r2, r2s, r3), (r3, r3s, r4), (r4, r4s, r5)):
    linea(d["der"], d["mid"], s["izq"], d["mid"], VERDE)
    si_no(d["der"] - 0.05, d["mid"] - 0.24, "Sí")
    linea(C2, d["bot"], C2, sig["top"], VERDE)
    si_no(C2 + 0.02, d["bot"] - 0.02, "No")
    linea(s["der"], d["mid"], XB, d["mid"], VERDE, flecha=False)
recorrido([(XB, r2["mid"]), (XB, r6["mid"]), (r6["der"], r6["mid"])], VERDE)
linea(C2, r5["bot"], C2, r6["top"], AZUL)
linea(C2, r6["bot"], C2, r7["top"], ROJO)

# el retardo medido en la parte 1 es el que usa la estimación de la parte 2
recorrido([(l6["der"], l6["mid"]), (6.77, l6["mid"]), (6.77, r5["mid"]), (r5["izq"], r5["mid"])], AZUL, True)
etiqueta(4.0, 6.24, 2.7, 0.2, "retardo, histéresis y ganancia medidos", AZUL, 7.5, PP_ALIGN.RIGHT)

etiqueta(0.92, 6.52, 8.2, 0.25, "El Arduino solo mueve y lee (máx. 3° por orden); el modelo del servo se calcula en el PC.",
         GRIS, 8.5, PP_ALIGN.CENTER)

prs.save(SALIDA)
print(SALIDA)
