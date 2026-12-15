"""Diapositiva editable: limitaciones y trabajo futuro (nota 2, 8-dic-2026).

Cada limitación (rojo) apunta a su trabajo futuro (verde); abajo, en azul, para qué se puede usar.
Uso: python diapo_limitaciones_pptx.py Tesis_Presentacion_davidv.3.pptx Diapositiva_limitaciones_trabajo_futuro.pptx
"""
import sys

from lxml import etree
from pptx import Presentation
from pptx.dml.color import RGBColor
from pptx.enum.shapes import MSO_SHAPE, MSO_CONNECTOR
from pptx.enum.text import PP_ALIGN, MSO_ANCHOR
from pptx.oxml.ns import qn
from pptx.util import Emu, Pt

ORIGEN, SALIDA = sys.argv[1], sys.argv[2]

AZUL = RGBColor(0x00, 0x20, 0x60)
AZUL_F = RGBColor(0xE8, 0xEE, 0xF8)
ROJO = RGBColor(0xB5, 0x22, 0x2B)
ROJO_F = RGBColor(0xFB, 0xEA, 0xEA)
VERDE = RGBColor(0x1E, 0x7B, 0x3C)
VERDE_F = RGBColor(0xE7, 0xF4, 0xEA)
GRIS = RGBColor(0x55, 0x55, 0x55)
TXT = RGBColor(0x1E, 0x1E, 0x1E)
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
        sh.text_frame.paragraphs[0].runs[0].text = "Limitaciones y trabajo futuro"
        for r in sh.text_frame.paragraphs[0].runs[1:]:
            r.text = ""
        sh.width = I(9)
    if sh.name == "CuadroTexto 10":
        sh.text_frame.paragraphs[0].runs[0].text = (
            "El método funcionó; el mayor reto fue la plataforma física, que es muy limitada")
        sh.text_frame.paragraphs[0].alignment = PP_ALIGN.LEFT
        sh.width = I(9)
        sh.text_frame.paragraphs[0].runs[0].font.size = Pt(14)
        sh.text_frame.word_wrap = True
        sh.left, sh.top, sh.height = I(1.19), I(1.27), I(0.3)


def runs(p, texto, tam, color, negrita=False, cursiva=False):
    r = p.add_run()
    r.text = texto
    r.font.size, r.font.bold, r.font.italic, r.font.name = Pt(tam), negrita, cursiva, F
    r.font.color.rgb = color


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
    tf.margin_left = tf.margin_right = I(0.1)
    tf.margin_top = tf.margin_bottom = I(0.03)
    tf.word_wrap = True
    tf.vertical_anchor = MSO_ANCHOR.MIDDLE
    return s


def tarjeta(x, y, w, h, titulo, detalle, color, fondo, alinear=PP_ALIGN.LEFT, tam=10):
    s = forma(x, y, w, h, fondo, color)
    tf = s.text_frame
    p = tf.paragraphs[0]
    p.alignment = alinear
    runs(p, titulo, 11, color, True)
    p = tf.add_paragraph()
    p.alignment = alinear
    runs(p, detalle, tam, TXT)
    return s


def texto(x, y, w, h, t, color, tam, negrita=True, alinear=PP_ALIGN.CENTER):
    s = forma(x, y, w, h)
    s.text_frame.margin_left = s.text_frame.margin_right = I(0)
    p = s.text_frame.paragraphs[0]
    p.alignment = alinear
    runs(p, t, tam, color, negrita)
    return s


def flecha(x1, y1, x2, y2, color, grosor=2.0):
    c = slide.shapes.add_connector(MSO_CONNECTOR.STRAIGHT, I(x1), I(y1), I(x2), I(y2))
    c.line.color.rgb = color
    c.line.width = Pt(grosor)
    t = etree.SubElement(c.line._get_or_add_ln(), qn("a:tailEnd"))
    t.set("type", "triangle")
    t.set("w", "med")
    t.set("len", "med")


# leyenda de colores
for k, (txt, col, fon) in enumerate((("Limitación", ROJO, ROJO_F), ("Trabajo futuro", VERDE, VERDE_F),
                                     ("Aplicación", AZUL, AZUL_F))):
    x = 9.6 + [0, 1.05, 2.25][k]
    forma(x, 1.36, 0.14, 0.14, fon, col, MSO_SHAPE.RECTANGLE, 1.0)
    texto(x + 0.18, 1.31, 1.0, 0.24, txt, col, 9, False, PP_ALIGN.LEFT)

XL, WL = 0.95, 5.0          # columna de limitaciones
XF, WF = 6.75, 5.65         # columna de trabajo futuro
texto(XL, 1.72, WL, 0.3, "LIMITACIONES", ROJO, 12)
texto(XF, 1.72, WF, 0.3, "TRABAJO FUTURO", VERDE, 12)

FILAS = [
    ("Velocidad y torque",
     "Servos MG996R: ~0,17 s/60° y ~10 kg·cm; retardo medido de 66 a 99 ms. "
     "Por seguridad, máximo 3° por orden: las marchas son lentas.",
     "Mejor plataforma y actuadores",
     "Estructura más rígida y liviana; servos con realimentación (bus serie, Dynamixel) "
     "o motores BLDC. Referencias: Petoi Bittle, Unitree Go2, MIT Mini Cheetah."),
    ("Dinámica",
     "Se desarrolló y entrenó en simulación (contacto, fricción, masas). "
     "En el robot real, suspendido, se comprobó la parte cinemática.",
     "Pruebas físicas en el suelo",
     "Caminar sobre el suelo para validar la dinámica, medir la velocidad real "
     "y la robustez ante empujones y terrenos irregulares."),
    ("Sensado",
     "Los servos no reportan su posición: se mide con encoders externos. "
     "Sin IMU instalada en el robot.",
     "Más sensores",
     "IMU para la orientación, sensores de contacto o fuerza en las patas "
     "y cámaras a bordo para ver el entorno."),
    ("Alimentación y control por cable",
     "Fuente externa y PC conectado por USB al Arduino: el robot no es autónomo.",
     "Robot inalámbrico",
     "Modelado energético (consumo por marcha → autonomía) para elegir batería LiPo y regulador; "
     "cómputo a bordo (Raspberry Pi o Jetson) con Wi-Fi."),
]
Y0, H, PASO = 2.1, 0.82, 0.92
for k, (tl, dl, tf_, df) in enumerate(FILAS):
    y = Y0 + k * PASO
    tarjeta(XL, y, WL, H, tl, dl, ROJO, ROJO_F)
    tarjeta(XF, y, WF, H, tf_, df, VERDE, VERDE_F)
    flecha(XL + WL + 0.08, y + H / 2, XF - 0.08, y + H / 2, GRIS)

# aplicación
ya = Y0 + 4 * PASO + 0.05
s = forma(XL, ya, XF + WF - XL, 0.78, AZUL_F, AZUL)
tf = s.text_frame
p = tf.paragraphs[0]
p.alignment = PP_ALIGN.LEFT
runs(p, "¿Para qué se puede usar ya?  ", 11, AZUL, True)
runs(p, "El método (PPO + modelo del servo + sim-to-real) se migra a otro cuadrúpedo cambiando "
        "dimensiones y parámetros de los servos.", 10, TXT)
p = tf.add_paragraph()
p.alignment = PP_ALIGN.LEFT
runs(p, "Con una plataforma mejor: ", 10, AZUL, True)
runs(p, "competencias como RoboCup Rescue o el Quadruped Robot Challenge (ICRA), "
        "búsqueda y rescate, e inspección de espacios de difícil acceso.", 10, TXT)

prs.save(SALIDA)
print(SALIDA)
