"""Crea una presentación de una sola diapositiva editable con la recompensa del PPO.

Parte de la presentación del usuario (para conservar fondo, logo y estilo), deja solo la
diapositiva 28, le quita su contenido y escribe la ecuación y las variables como texto editable.
"""
import copy
import re
import sys

from pptx import Presentation
from pptx.dml.color import RGBColor
from pptx.enum.shapes import MSO_SHAPE
from pptx.enum.text import PP_ALIGN, MSO_ANCHOR
from pptx.oxml.ns import qn
from pptx.util import Emu, Pt

ORIGEN, SALIDA = sys.argv[1], sys.argv[2]
AZUL = RGBColor(0x00, 0x20, 0x60)
ROJO = RGBColor(0xB5, 0x22, 0x2B)
FONDO_P = RGBColor(0xEC, 0xEF, 0xF8)
FONDO_C = RGBColor(0xFA, 0xF3, 0xE3)
TXT = RGBColor(0x1E, 0x1E, 0x1E)
BLANCO = RGBColor(0xFF, 0xFF, 0xFF)
FUENTE_EC = "Cambria Math"
FUENTE_TXT = "Arial"

prs = Presentation(ORIGEN)

# --- Dejar solo la diapositiva 28 -------------------------------------------------------
CONSERVAR = 27
lista = prs.slides._sldIdLst
for i, sld in reversed(list(enumerate(list(lista)))):
    if i != CONSERVAR:
        prs.part.drop_rel(sld.get(qn("r:id")))
        lista.remove(sld)
slide = prs.slides[0]

for sh in list(slide.shapes):
    if sh.name not in ("Rectangle 7", "CuadroTexto 9", "CuadroTexto 10",
                       "Marcador de número de diapositiva 1"):
        sh._element.getparent().remove(sh._element)
for sh in slide.shapes:
    if sh.name == "CuadroTexto 10":
        sh.text_frame.paragraphs[0].runs[0].text = "Recompensa del PPO"
        sh.text_frame.paragraphs[0].alignment = PP_ALIGN.LEFT
        sh.width = Emu(4000000)


# --- Texto con subíndices y superíndices: x_{ab} y x^{2} --------------------------------
def runs(parrafo, texto, tam, color, fuente, negrita=False):
    for trozo in re.split(r"([_^]\{[^}]*\})", texto):
        if not trozo:
            continue
        base = 0
        if trozo.startswith("_{"):
            trozo, base = trozo[2:-1], -25000
        elif trozo.startswith("^{"):
            trozo, base = trozo[2:-1], 30000
        r = parrafo.add_run()
        r.text = trozo
        f = r.font
        f.size, f.bold, f.name = Pt(tam), negrita, fuente
        f.color.rgb = color
        if base:
            r._r.get_or_add_rPr().set("baseline", str(base))


def caja(x, y, w, h, fondo=None, forma=MSO_SHAPE.ROUNDED_RECTANGLE):
    s = slide.shapes.add_shape(forma, Emu(x), Emu(y), Emu(w), Emu(h))
    s.shadow.inherit = False
    if fondo is None:
        s.fill.background()
    else:
        s.fill.solid()
        s.fill.fore_color.rgb = fondo
    s.line.fill.background()
    if forma == MSO_SHAPE.ROUNDED_RECTANGLE:
        s.adjustments[0] = 0.08
    tf = s.text_frame
    tf.margin_left = tf.margin_right = Emu(60000)
    tf.margin_top = tf.margin_bottom = Emu(20000)
    tf.word_wrap = True
    return s


def texto(x, y, w, h, lineas, alinear=PP_ALIGN.LEFT, ancla=MSO_ANCHOR.MIDDLE):
    """lineas: lista de párrafos; cada párrafo es lista de (texto, tamaño, color, fuente, negrita)."""
    s = caja(x, y, w, h)
    tf = s.text_frame
    tf.vertical_anchor = ancla
    for i, partes in enumerate(lineas):
        p = tf.paragraphs[0] if i == 0 else tf.add_paragraph()
        p.alignment = alinear
        for t, tam, color, fuente, negrita in partes:
            runs(p, t, tam, color, fuente, negrita)
    return s


M = 914400 // 10  # 0,1 pulgada

# --- Ecuación -----------------------------------------------------------------------------
X0, W = 10 * M, 104 * M
caja(X0, 18 * M, W, 15 * M, AZUL)
EC = 19
texto(X0, 18 * M, W, 15 * M, [
    [("r_{t} = 1 + w_{av}·Δx − w_{act}(φ^{2} + ϑ^{2}) − 25(h − 0,235)^{2} − 0,25‖e_{q}‖^{2} − 0,04‖Δq‖^{2}",
      EC, BLANCO, FUENTE_EC, False)],
    [("− w_{lat}·y^{2} − w_{giro}·ψ^{2} − w_{suav}·Σ_{j}[(Δq_{t,j} − Δq_{t−1,j}) / 0,02]^{2} − w_{cox}·ē^{2}_{coxa}",
      EC, BLANCO, FUENTE_EC, False)],
    [("al completar cada ciclo:  ", 14, RGBColor(0xDD, 0xE3, 0xF3), FUENTE_TXT, False),
     ("− w_{gc}(Δψ_{ciclo})^{2}", 16, RGBColor(0xDD, 0xE3, 0xF3), FUENTE_EC, False)],
], alinear=PP_ALIGN.CENTER)

# --- Tarjetas -------------------------------------------------------------------------------
YT, HT = 35 * M, 33 * M
XP, WP = X0, 29 * M
XC, WC = X0 + 31 * M, W - 31 * M
caja(XP, YT, WP, HT, FONDO_P)
caja(XC, YT, WC, HT, FONDO_C)

ic = caja(XP + 3 * M, YT + 2 * M, 5 * M, 5 * M, AZUL, MSO_SHAPE.OVAL)
p = ic.text_frame.paragraphs[0]
p.alignment = PP_ALIGN.CENTER
ic.text_frame.vertical_anchor = MSO_ANCHOR.MIDDLE
runs(p, "✔", 20, BLANCO, "Segoe UI Symbol", True)
texto(XP + 9 * M, YT + 2 * M, 20 * M, 5 * M, [[("Premia", 24, AZUL, FUENTE_TXT, True)]])

ic = caja(XC + 3 * M, YT + 2 * M, 5 * M, 5 * M, ROJO, MSO_SHAPE.NO_SYMBOL)
ic.adjustments[0] = 0.16
texto(XC + 9 * M, YT + 2 * M, 20 * M, 5 * M, [[("Castiga", 24, ROJO, FUENTE_TXT, True)]])

ALTO = 44 * M // 10   # alto de cada renglón


def renglon(x, y, simbolo, significado, color, ancho_sim, ancho_txt, tam_sim=16):
    texto(x, y, ancho_sim, ALTO, [[(simbolo, tam_sim, color, FUENTE_EC, False)]])
    texto(x + ancho_sim, y, ancho_txt, ALTO, [[(significado, 12, TXT, FUENTE_TXT, False)]])


premia = [
    ("1", "por cada paso de 30 ms que el robot sigue de pie"),
    ("Δx", "avance hacia adelante en el paso (m)"),
    ("w_{av}", "peso del avance"),
]
y = YT + 9 * M
for s, t in premia:
    renglon(XP + 2 * M, y, s, t, AZUL, 5 * M, 21 * M)
    y += 6 * M

izq = [
    ("φ, ϑ", "alabeo y cabeceo del cuerpo (rad)"),
    ("h", "altura del cuerpo; de pie, 0,235 m"),
    ("e_{q}", "diferencia entre los ángulos y la marcha nominal (rad)"),
    ("Δq", "corrección que suma la política (rad)"),
    ("y", "desvío lateral acumulado (m)"),
]
der = [
    ("ψ", "giro del rumbo desde el inicio (rad)"),
    ("Δq_{t,j} − Δq_{t−1,j}", "cambio de la corrección de la articulación j"),
    ("0,02", "cambio máximo de la corrección por paso (rad)"),
    ("ē^{2}_{coxa}", "desviación media de las coxas (°²)"),
    ("Δψ_{ciclo}", "giro en un ciclo completo (°)"),
]
y = int(YT + 7.5 * M)
for s, t in izq:
    renglon(XC + 2 * M, y, s, t, ROJO, 6 * M, 29 * M)
    y += ALTO
y = int(YT + 7.5 * M)
for s, t in der:
    largo = s.startswith("Δq_")
    renglon(XC + 38 * M, y, s, t, ROJO, (12 if largo else 7) * M, (22 if largo else 27) * M, 13 if largo else 16)
    y += ALTO

texto(XC + 2 * M, int(YT + HT - 3.4 * M), WC - 4 * M, 3 * M, [[
    ("w_{act}, w_{lat}, w_{giro}, w_{suav}, w_{cox}, w_{gc}", 12, RGBColor(0x55, 0x55, 0x55), FUENTE_EC, False),
    (": peso de cada castigo, elegido para cada marcha.", 11, RGBColor(0x55, 0x55, 0x55), FUENTE_TXT, False),
]])

prs.save(SALIDA)
print(SALIDA)
