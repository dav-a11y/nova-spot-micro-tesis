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
        sh.text_frame.paragraphs[0].runs[0].text = "Arquitectura completa del aprendizaje: PPO residual, actor–crítico y sim-to-real"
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


# ------------------------------------------------------------------ bandas
Y0, Y1 = 1.62, 6.35
bandas = [
    (0.82, 2.18, "1. Sim-to-real", VERDE, RGBColor(0xF6, 0xF8, 0xF4)),
    (3.17, 4.76, "2. Entrenamiento PPO residual (MuJoCo)", AZUL, RGBColor(0xF4, 0xF6, 0xFB)),
    (8.09, 3.1, "3. Ejecución en el robot real", VERDE, RGBColor(0xF6, 0xF8, 0xF4)),
]
for x, w, t, c, f in bandas:
    forma(x, Y0, w, Y1 - Y0, f, None, radio=0.04)
    s = forma(x, Y0, w, 0.3, c, None, radio=0.25)
    p = s.text_frame.paragraphs[0]
    p.alignment = PP_ALIGN.CENTER
    runs(p, t, 10.5, BLANCO, True)

# ------------------------------------------------------------------ 1. sim-to-real
AX, AW = 0.92, 1.98
bloque(AX, 1.98, AW, 0.8, "Robot real suspendido",
       ["geometría: fémur 108,", "tibia 155, coxa 35 mm", "caminatas con sensores", "y cámaras"], VERDE, VERDE_F)
bloque(AX, 2.88, AW, 0.84, "Actuador identificado",
       ["retardo ≈ 99 ms", "zona muerta 0,4°", "ganancia por articulación", "límite de 3° por orden"], VERDE, VERDE_F)
bloque(AX, 3.82, AW, 1.2, "MuJoCo del robot real",
       ["nova_sm3_real.xml", "aleatorización en cada episodio:", "retardo 60–120 ms", "fuerza ±5 %",
        "sesgo del sensor ±1°, ruido 1°"], AZUL, AZUL_F)
linea(1.91, 2.78, 1.91, 2.88, VERDE)
linea(1.91, 3.72, 1.91, 3.82, VERDE)

# leyenda
for i, (c, t) in enumerate([(AZUL, "simulación"), (ROJO, "redes neuronales y PPO"), (VERDE, "robot real")]):
    y = 5.25 + i * 0.3
    forma(AX + 0.05, y + 0.06, 0.18, 0.18, c, None, radio=0.2)
    etiqueta(AX + 0.28, y, 1.65, 0.3, t, TXT, 8.5, PP_ALIGN.LEFT, cursiva=False)

# ------------------------------------------------------------------ 2. entrenamiento
B1, B2, B3, BW = 3.27, 4.87, 6.47, 1.36
R1, R2, R3, R4 = 1.98, 3.27, 4.5, 5.6
H1, H2, H3, H4 = 0.92, 0.95, 0.85, 0.62
bloque(B1, R1, BW, H1, "Observación s_{t}",
       ["22 valores:", "8 ángulos (fémur y tibia)", "sen y cos de la fase φ", "12 correcciones previas"], AZUL, AZUL_F, 8)
bloque(B2, R1, BW, H1, "Actor π_{θ}",
       ["red 22→64→64→12", "activación tanh", "media μ y σ aprendida"], ROJO, ROJO_F, 8)
bloque(B3, R1, BW, H1, "Acción a_{t}",
       ["12 valores en [−1, 1]", "sorteada de N(μ, σ)", "para explorar"], ROJO, ROJO_F, 8)
bloque(B3, R2, BW, H2, "Capa residual",
       ["Δq objetivo = 0,08·a", "(máx. ±4,6°)", "cambio ≤ 0,02 rad/paso", "coxas = 0"], AZUL, AZUL_F, 8)
bloque(B2, R2, BW, H2, "Suma con la marcha",
       ["q = q_{nom}(φ) + Δq", "marcha nominal: gateo,", "paso, trote, carrera,", "galope o pace"], AZUL, AZUL_F, 8)
bloque(B1, R2, BW, H2, "MuJoCo: paso de 30 ms",
       ["aplica retardo, zona", "muerta y topes", "y mueve el robot", "simulado"], AZUL, AZUL_F, 8)
bloque(B1, R3, BW, H3, "Recompensa r_{t}",
       ["premia seguir de pie", "y avanzar; castiga", "inclinarse, desviarse,", "girar y sacudir"], AZUL, AZUL_F, 8)
bloque(B2, R3, BW, H3, "Crítico V_{ϕ}(s)",
       ["red 22→64→64→1", "activación tanh", "estima la recompensa", "futura desde s"], ROJO, ROJO_F, 8)
bloque(B3, R3, BW, H3, "Ventaja Â_{t} (GAE)",
       ["¿la acción fue mejor", "o peor de lo esperado?", "γ = 0,99 · λ = 0,95"], ROJO, ROJO_F, 8)
s = bloque(B1, R4, B3 + BW - B1, H4, "Actualización PPO (cada 2048 pasos)",
           ["objetivo recortado ε = 0,2 · 10 pasadas · minilotes de 256 · se detiene si KL > 0,03 · aprendizaje 10^{−4}"],
           ROJO, ROJO_F, 8)

cy1, cy2, cy3 = R1 + H1 / 2, R2 + H2 / 2, R3 + H3 / 2
linea(B1 + BW, cy1 - 0.15, B2, cy1 - 0.15, AZUL)                      # obs -> actor
linea(B2 + BW, cy1, B3, cy1, ROJO)                                    # actor -> acción
linea(B3 + BW / 2, R1 + H1, B3 + BW / 2, R2, ROJO)                    # acción -> residual
linea(B3, cy2, B2 + BW, cy2, AZUL)                                    # residual -> suma
linea(B2, cy2, B1 + BW, cy2, AZUL)                                    # suma -> MuJoCo
linea(B1 + BW / 2, R2, B1 + BW / 2, R1 + H1, AZUL)                    # MuJoCo -> obs
etiqueta(B1 + BW / 2 + 0.03, R1 + H1, 0.6, 0.35, "s_{t+1}", AZUL, 8.5, PP_ALIGN.LEFT)
linea(B1 + BW / 2, R2 + H2, B1 + BW / 2, R3, AZUL)                    # MuJoCo -> recompensa
linea(B1 + BW, cy3, B2, cy3, AZUL)                                    # recompensa -> crítico
linea(B2 + BW, cy3, B3, cy3, ROJO)                                    # crítico -> ventaja
linea(B3 + BW / 2, R3 + H3, B3 + BW / 2, R4, ROJO)                    # ventaja -> PPO
linea(B2 + BW / 2, R4, B2 + BW / 2, R3 + H3, ROJO, punteada=True)     # PPO -> crítico
etiqueta(B2 + BW / 2 + 0.03, R3 + H3 - 0.04, 0.8, 0.28, "ajusta ϕ", ROJO, 8, PP_ALIGN.LEFT)
xm = (B1 + BW + B2) / 2
recorrido([(xm, R4), (xm, cy1 + 0.25), (B2, cy1 + 0.25)], ROJO, punteada=True)   # PPO -> actor
etiqueta(xm - 0.02, R2 - 0.33, 0.8, 0.28, "ajusta θ", ROJO, 8, PP_ALIGN.LEFT)

# ------------------------------------------------------------------ 3. robot real
CX, CW = 8.17, 2.94
bloque(CX, 1.98, CW, 0.74, "Política entrenada (policy.zip)",
       ["solo el actor: usa la media μ, sin azar", "el crítico ya no se necesita"], ROJO, ROJO_F)
bloque(CX, 2.9, CW, 0.98, "PC con Ubuntu, cada 30 ms",
       ["sensores → observación de 22 valores", "actor → Δq con los mismos recortes",
        "q = q_{nom} + Δq → topes → grados de servo"], VERDE, VERDE_F)
bloque(CX, 4.06, CW, 0.66, "Arduino Uno + PCA9685",
       ["topes y 3° por orden en el firmware", "PWM a los 12 servos MG996R"], VERDE, VERDE_F)
bloque(CX, 4.9, CW, 0.98, "Robot y sensores",
       ["potenciómetros y encoders AS5600", "sin sensor: orden retrasada 99 ms",
        "cámaras: comparan robot y simulación"], VERDE, VERDE_F)
linea(B3 + BW, R1 + 0.37, CX, R1 + 0.37, ROJO)                        # entrenamiento -> robot
etiqueta(B3 + BW - 0.1, R1 - 0.05, 0.7, 0.3, "al terminar", ROJO, 7.5)
xc = CX + CW / 2
linea(xc, 2.72, xc, 2.9, ROJO)
linea(xc, 3.88, xc, 4.06, VERDE)
linea(xc, 4.72, xc, 4.9, VERDE)
recorrido([(CX, 5.39), (CX - 0.06, 5.39), (CX - 0.06, 3.39), (CX, 3.39)], VERDE)  # sensores -> PC
etiqueta(CX + 0.02, 4.72, 1.2, 0.2, "", GRIS)

# ------------------------------------------------------------------ ciclo de mejora
recorrido([(xc, 5.88), (xc, 6.5), (0.87, 6.5), (0.87, 3.27), (AX, 3.27)], VERDE, punteada=True)
etiqueta(3.0, 6.38, 5.6, 0.25,
         "Ciclo de mejora (sim-to-real): lo medido en el robot corrige el modelo del actuador y se reentrena",
         VERDE, 8.5, fondo=BLANCO)

prs.save(SALIDA)
print(SALIDA)
