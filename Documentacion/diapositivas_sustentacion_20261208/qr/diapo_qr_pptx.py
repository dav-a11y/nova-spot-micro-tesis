"""Diapositiva editable con los QR del repositorio y del video (9-dic-2026).
Uso: python diapo_qr_pptx.py Tesis_Presentacion_davidv.3.pptx Diapositiva_QR.pptx carpeta_qr
"""
import sys
from pptx import Presentation
from pptx.dml.color import RGBColor
from pptx.enum.shapes import MSO_SHAPE
from pptx.enum.text import PP_ALIGN, MSO_ANCHOR
from pptx.oxml.ns import qn
from pptx.util import Emu, Pt

ORIGEN, SALIDA, CARPETA = sys.argv[1:4]
AZUL, AZUL_F = RGBColor(0x00, 0x20, 0x60), RGBColor(0xE8, 0xEE, 0xF8)
ROJO, ROJO_F = RGBColor(0xB5, 0x22, 0x2B), RGBColor(0xFB, 0xEA, 0xEA)
TXT, BLANCO, F = RGBColor(0x1E, 0x1E, 0x1E), RGBColor(0xFF, 0xFF, 0xFF), "Arial"
I = lambda v: Emu(int(v * 914400))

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
        sh.text_frame.paragraphs[0].runs[0].text = "Repositorio y evidencia"
        for r in sh.text_frame.paragraphs[0].runs[1:]:
            r.text = ""
    if sh.name == "CuadroTexto 10":
        p = sh.text_frame.paragraphs[0]
        p.runs[0].text = "Escanee con la cámara del celular"
        p.alignment = PP_ALIGN.LEFT
        p.runs[0].font.size = Pt(14)
        sh.text_frame.word_wrap = True
        sh.width = I(9)
        sh.left, sh.top, sh.height = I(1.19), I(1.27), I(0.3)


def run(p, t, tam, col, b=False):
    r = p.add_run(); r.text = t
    r.font.size, r.font.bold, r.font.name = Pt(tam), b, F
    r.font.color.rgb = col


def tarjeta(x, titulo, img, sub, url, col, fon):
    y, w, h = 1.85, 4.3, 4.85
    s = slide.shapes.add_shape(MSO_SHAPE.ROUNDED_RECTANGLE, I(x), I(y), I(w), I(h))
    s.shadow.inherit = False; s.adjustments[0] = 0.05
    s.fill.solid(); s.fill.fore_color.rgb = fon
    s.line.color.rgb = col; s.line.width = Pt(1.5)
    c = slide.shapes.add_shape(MSO_SHAPE.ROUNDED_RECTANGLE, I(x), I(y), I(w), I(0.5))
    c.shadow.inherit = False; c.adjustments[0] = 0.2
    c.fill.solid(); c.fill.fore_color.rgb = col; c.line.fill.background()
    p = c.text_frame.paragraphs[0]; p.alignment = PP_ALIGN.CENTER
    run(p, titulo, 15, BLANCO, True)
    lado = 3.3
    fondo = slide.shapes.add_shape(MSO_SHAPE.RECTANGLE, I(x + (w - lado) / 2 - 0.05), I(y + 0.65), I(lado + 0.1), I(lado + 0.1))
    fondo.shadow.inherit = False; fondo.fill.solid(); fondo.fill.fore_color.rgb = BLANCO; fondo.line.fill.background()
    slide.shapes.add_picture(img, I(x + (w - lado) / 2), I(y + 0.7), I(lado), I(lado))
    t = slide.shapes.add_textbox(I(x + 0.1), I(y + 4.1), I(w - 0.2), I(0.9))
    tf = t.text_frame; tf.word_wrap = True; tf.vertical_anchor = MSO_ANCHOR.TOP
    p = tf.paragraphs[0]; p.alignment = PP_ALIGN.CENTER
    run(p, sub, 11, TXT)
    p = tf.add_paragraph(); p.alignment = PP_ALIGN.CENTER
    run(p, url, 9.5, col, True)


tarjeta(1.97, "CÓDIGO EN GITHUB", f"{CARPETA}/solo_github.png",
        "Código, políticas entrenadas y guías para reproducir",
        "github.com/dav-a11y/nova-spot-micro-tesis", AZUL, AZUL_F)
tarjeta(7.07, "VIDEO DE EVIDENCIA", f"{CARPETA}/solo_video.png",
        "El robot caminando con las políticas PPO",
        "youtube.com/watch?v=IaDDU7bV1ag", ROJO, ROJO_F)
prs.save(SALIDA)
print(SALIDA, prs.slide_width / 914400, prs.slide_height / 914400)
