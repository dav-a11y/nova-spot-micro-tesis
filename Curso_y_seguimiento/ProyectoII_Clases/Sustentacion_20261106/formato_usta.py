"""Aplica el formato de la plantilla USTA (fotos de referencia) a la sustentación.

Uso: python formato_usta.py entrada.pptx salida.pptx logo.png
"""
import copy
import sys

from lxml import etree
from pptx import Presentation
from pptx.dml.color import RGBColor
from pptx.enum.shapes import MSO_CONNECTOR, MSO_SHAPE
from pptx.enum.text import MSO_ANCHOR, PP_ALIGN
from pptx.oxml.ns import qn
from pptx.util import Pt

ENT, SAL, LOGO = sys.argv[1:4]
U = 9144  # 1 unidad = 1/1000 de pulgada aprox.; diapositiva = 1333 x 750


def u(v):
    return int(round(v * U))


NAVY = RGBColor(0x1F, 0x2A, 0x55)
GOLD = RGBColor(0xE0, 0xB0, 0x2E)
BLUE = RGBColor(0x2F, 0x5C, 0xB8)
RED = RGBColor(0xB2, 0x22, 0x34)
DARK = RGBColor(0x26, 0x26, 0x26)
WHITE = RGBColor(0xFF, 0xFF, 0xFF)
SERIF = "Times New Roman"

# Diapositivas que se dejan igual (portada, título, gracias, preguntas)
CONSERVAR = {1, 2, 47, 48}
DIVISORES = {4, 9, 12, 17, 19, 23, 32, 40, 44}
SECCION = {}
for i in (13, 14, 15, 16):
    SECCION[i] = "MARCO TEÓRICO"
for i in (21, 22):
    SECCION[i] = "METODOLOGÍA"
for i in range(24, 32):
    SECCION[i] = "DESARROLLO"
for i in range(33, 40):
    SECCION[i] = "RESULTADOS"
SECCION[41] = "CONCLUSIONES"
SECCION[45] = SECCION[46] = "BIBLIOGRAFÍA"

# Nodos del flujo del sistema (se repite a la derecha, como en la referencia)
NODOS = ["Plataforma física", "Modelado cinemático y dinámico", "Modelo del actuador",
         "Marchas nominales", "Simulación en MuJoCo", "Control PPO residual"]
OE = ["OE1", "OE2", "OE2", "OE1", "OE2", "OE3"]
DIAMANTE = "Evaluación de la marcha"
SALIDAS = ["Simulación", "Robot real"]
RESALTE = {21: "Plataforma física", 22: "Robot real", 24: "Plataforma física",
           25: "Plataforma física", 26: "Simulación en MuJoCo",
           27: "Modelado cinemático y dinámico", 28: "Modelo del actuador",
           29: "Control PPO residual", 30: "Control PPO residual", 31: "Control PPO residual",
           33: "Control PPO residual", 34: "Simulación", 35: "Simulación", 36: "Simulación",
           37: "Simulación", 38: "Simulación", 39: "Robot real"}

COLORES = {"A31A9A": "B22234", "F6EAF5": "FBF3E2"}


# ---------------------------------------------------------------- utilidades
def poligono(slide, puntos, color):
    fb = slide.shapes.build_freeform(u(puntos[0][0]), u(puntos[0][1]), scale=1.0)
    fb.add_line_segments([(u(x), u(y)) for x, y in puntos[1:]], close=True)
    sh = fb.convert_to_shape()
    sh.fill.solid()
    sh.fill.fore_color.rgb = color
    sh.line.fill.background()
    sh.shadow.inherit = False
    return sh


def caja(slide, forma, x, y, w, h, relleno=None, linea=None, ancho_linea=1.0):
    sh = slide.shapes.add_shape(forma, u(x), u(y), u(w), u(h))
    if relleno is None:
        sh.fill.background()
    else:
        sh.fill.solid()
        sh.fill.fore_color.rgb = relleno
    if linea is None:
        sh.line.fill.background()
    else:
        sh.line.color.rgb = linea
        sh.line.width = Pt(ancho_linea)
    sh.shadow.inherit = False
    return sh


def texto(sh, lineas, tam, color=DARK, negrita=False, fuente=SERIF, alin=PP_ALIGN.CENTER,
          ancla=MSO_ANCHOR.MIDDLE, margen=2):
    tf = sh.text_frame
    tf.word_wrap = True
    tf.vertical_anchor = ancla
    for lado in ("margin_left", "margin_right", "margin_top", "margin_bottom"):
        setattr(tf, lado, u(margen))
    if isinstance(lineas, str):
        lineas = [lineas]
    for k, ln in enumerate(lineas):
        par = tf.paragraphs[0] if k == 0 else tf.add_paragraph()
        par.alignment = alin
        if isinstance(ln, tuple):
            ln, t2, n2 = ln
        else:
            t2, n2 = tam, negrita
        r = par.add_run()
        r.text = ln
        r.font.size = Pt(t2)
        r.font.bold = n2
        r.font.name = fuente
        r.font.color.rgb = color
    return sh


def cuadro_texto(slide, x, y, w, h, lineas, tam, **kw):
    sh = slide.shapes.add_textbox(u(x), u(y), u(w), u(h))
    return texto(sh, lineas, tam, **kw)


def flecha(slide, x1, y1, x2, y2, color=DARK, ancho=1.0, punta=True, punteada=False):
    c = slide.shapes.add_connector(MSO_CONNECTOR.STRAIGHT, u(x1), u(y1), u(x2), u(y2))
    c.line.color.rgb = color
    c.line.width = Pt(ancho)
    ln = c.line._get_or_add_ln()
    if punteada:
        etree.SubElement(ln, qn("a:prstDash")).set("val", "sysDot")
    if punta:
        t = etree.SubElement(ln, qn("a:tailEnd"))
        t.set("type", "triangle")
        t.set("w", "med")
        t.set("len", "med")
    return c


def al_fondo(slide, shapes):
    arbol = slide.shapes._spTree
    for k, sh in enumerate(shapes):
        arbol.remove(sh._element)
        arbol.insert(2 + k, sh._element)


def borrar(sh):
    sh._element.getparent().remove(sh._element)


def poner_fuente_serif(slide):
    """Cambia Arial/Calibri por Times New Roman (no toca Cambria Math)."""
    orden_post = {qn(t) for t in ("a:ea", "a:cs", "a:sym", "a:hlinkClick", "a:hlinkMouseOver",
                                  "a:rtl", "a:extLst")}
    for tag in ("a:rPr", "a:endParaRPr", "a:defRPr"):
        for rpr in slide._element.iter(qn(tag)):
            lat = rpr.find(qn("a:latin"))
            if lat is not None:
                tf = lat.get("typeface")
                if tf == "Arial Black":
                    lat.set("typeface", SERIF)
                    rpr.set("b", "1")
                elif tf in ("Arial", "Calibri") or tf.startswith("+"):
                    lat.set("typeface", SERIF)
                continue
            lat = etree.Element(qn("a:latin"))
            lat.set("typeface", SERIF)
            pos = len(rpr)
            for k, h in enumerate(rpr):
                if h.tag in orden_post:
                    pos = k
                    break
            rpr.insert(pos, lat)


def recolorear(elem):
    for c in elem.iter(qn("a:srgbClr")):
        v = c.get("val").upper()
        if v in COLORES:
            c.set("val", COLORES[v])


def fondo_blanco(slide):
    cs = slide._element.find(qn("p:cSld"))
    bg = cs.find(qn("p:bg"))
    if bg is not None:
        cs.remove(bg)
    slide.background.fill.solid()
    slide.background.fill.fore_color.rgb = WHITE
    slide._element.set("showMasterSp", "0")


# ---------------------------------------------------------- elementos fijos
def franjas(slide):
    s = [
        poligono(slide, [(0, 10), (620, 10), (585, 44), (0, 44)], GOLD),
        poligono(slide, [(300, 6), (1333, 6), (1333, 50), (300, 12)], BLUE),
        poligono(slide, [(0, 708), (1150, 714), (1333, 716), (1333, 728), (0, 722)], GOLD),
        poligono(slide, [(220, 750), (1333, 726), (1333, 750)], BLUE),
    ]
    al_fondo(slide, s)


def logo(slide):
    b = caja(slide, MSO_SHAPE.ROUND_2_SAME_RECTANGLE, 1125, 0, 185, 150, NAVY)
    b.rotation = 180
    slide.shapes.add_picture(LOGO, u(1155), u(10), u(126), u(108))


def numero(slide, n):
    b = caja(slide, MSO_SHAPE.ROUNDED_RECTANGLE, 1250, 668, 58, 52, NAVY)
    b.adjustments[0] = 0.18
    texto(b, str(n), 20, color=WHITE, negrita=True)


def titulos(slide, titulo, subtitulo=None):
    cuadro_texto(slide, 125, 48, 960, 55, titulo, 30, negrita=True)
    if subtitulo:
        cuadro_texto(slide, 125, 100, 960, 40, subtitulo, 20, negrita=True)


# ------------------------------------------------------------ flujo lateral
def flujo(slide, x, w, y0, h, paso, tam, resalte=None, etiquetas=False):
    """Dibuja el diagrama de flujo del sistema y resalta un nodo en rojo."""
    cx = x + w / 2
    marco = None
    pendientes = []
    y = y0
    for k, nombre in enumerate(NODOS):
        if k == 0:
            n = caja(slide, MSO_SHAPE.ROUNDED_RECTANGLE, x + w * 0.12, y, w * 0.76, h,
                     RGBColor(0xD6, 0xC0, 0x7E))
            n.adjustments[0] = 0.5
        else:
            n = caja(slide, MSO_SHAPE.ROUNDED_RECTANGLE, x, y, w, h, RGBColor(0x86, 0xAE, 0xE6))
            n.adjustments[0] = 0.2
        texto(n, nombre, tam, color=RGBColor(0x1E, 0x29, 0x4F), fuente="Arial")
        if etiquetas:
            cuadro_texto(slide, x + w + 12, y, 70, h, OE[k], tam, color=RED, negrita=True,
                         alin=PP_ALIGN.LEFT)
        if nombre == resalte:
            marco = (x - 6, y - 5, w + 12, h + 10)
        pendientes.append((cx, y + h, cx, y + paso))
        y += paso
    hd = h * 1.45
    d = caja(slide, MSO_SHAPE.DIAMOND, x - w * 0.05, y, w * 1.1, hd, RGBColor(0xA8, 0xDE, 0xBB))
    texto(d, DIAMANTE, tam, color=RGBColor(0x1E, 0x29, 0x4F), fuente="Arial", margen=0)
    if etiquetas:
        cuadro_texto(slide, x + w * 1.05 + 12, y, 70, hd, "OE4", tam, color=RED, negrita=True,
                     alin=PP_ALIGN.LEFT)
    ys = y + hd + (paso - h) * 1.1
    ws = w * 0.46
    for k, nombre in enumerate(SALIDAS):
        sx = x if k == 0 else x + w - ws
        borde = x - w * 0.05 if k == 0 else x + w * 1.05
        flecha(slide, borde, y + hd / 2, sx + ws / 2, y + hd / 2, punta=False)
        flecha(slide, sx + ws / 2, y + hd / 2, sx + ws / 2, ys)
        o = caja(slide, MSO_SHAPE.ROUNDED_RECTANGLE, sx, ys, ws, h * 0.95,
                 RGBColor(0xD6, 0xC0, 0x7E))
        o.adjustments[0] = 0.5
        texto(o, nombre, tam, color=RGBColor(0x1E, 0x29, 0x4F), fuente="Arial")
        if nombre == resalte:
            marco = (sx - 5, ys - 5, ws + 10, h * 0.95 + 10)
    for f in pendientes:  # al final, para que la punta quede encima de la caja
        flecha(slide, *f, color=DARK, ancho=1.0)
    if marco:
        caja(slide, MSO_SHAPE.RECTANGLE, *marco, linea=RED, ancho_linea=2.25)


# ------------------------------------------------- rediseños puntuales
def planteamiento(slide):
    """Diap. 6: foto -> flechas rojas -> los cuatro problemas (como el árbol de la referencia)."""
    foto = next(s for s in slide.shapes if s.name == "Picture 11")
    pie = next(s for s in slide.shapes if s.name == "TextBox 165")
    foto.left, foto.top = u(125), u(180)
    pie.left, pie.top, pie.width = u(105), u(595), u(270)
    pie.text_frame.paragraphs[0].alignment = PP_ALIGN.CENTER
    dx = u(290)
    for s in slide.shapes:
        if s.name not in ("Picture 11", "TextBox 165") and s.top > u(150):
            s.left += dx
    # Recuadros con borde oscuro, como los de la referencia
    for s in slide.shapes:
        if s.name.startswith("Rounded Rectangle"):
            s.fill.solid()
            s.fill.fore_color.rgb = WHITE
            s.line.color.rgb = RGBColor(0x40, 0x40, 0x40)
            s.line.width = Pt(2)
    ys = [222.5, 332.5, 442.5, 552.5]
    flecha(slide, 355, 385, 385, 385, color=RED, ancho=2.5, punta=False)
    flecha(slide, 385, ys[0], 385, ys[-1], color=RED, ancho=2.5, punta=False)
    for y in ys:
        flecha(slide, 385, y, 412, y, color=RED, ancho=2.5)


def metodologia(slide):
    """Diap. 20: flechas «ETAPA 1..5» con llamadas punteadas, como la referencia."""
    datos = []
    for k in range(5):
        base = 199 + 5 * k
        nom = next(s for s in slide.shapes if s.name == f"TextBox {base + 1}").text_frame.text
        des = next(s for s in slide.shapes if s.name == f"TextBox {base + 2}").text_frame.text
        oe = next(s for s in slide.shapes if s.name == f"Rounded Rectangle {base + 3}").text_frame.text
        datos.append((nom, des, oe))
    for s in list(slide.shapes):
        if s.name != "TextBox 196" and s.top > u(150):
            borrar(s)
    sub = next(s for s in slide.shapes if s.name == "TextBox 196")
    sub.top = u(140)
    cols = [RGBColor(0x2E, 0x8B, 0x7A), RGBColor(0xC8, 0x64, 0x3B), RGBColor(0x7B, 0x3F, 0xA0),
            RGBColor(0x4C, 0xAF, 0x50), RGBColor(0x1B, 0x9A, 0xD0)]
    w, paso, h = 215, 172.5, 112
    for k in range(5):
        x = 125 + k * paso
        y = 395 if k % 2 == 0 else 335
        a = caja(slide, MSO_SHAPE.RIGHT_ARROW, x, y, w, h, cols[k])
        a.adjustments[0] = 0.62
        a.adjustments[1] = 0.42
        texto(a, [(f"ETAPA {k + 1}", 18, True), (datos[k][0], 11, True)], 18, color=WHITE,
              margen=4)
        a.text_frame.margin_right = u(40)
        cx = x + w * 0.42
        nom, des, oe = datos[k]
        if k % 2 == 1:  # llamada arriba
            ty, th = 190, 105
            flecha(slide, cx, ty + th + 6, cx, y + h * 0.2, color=cols[k], ancho=1.5,
                   punta=False, punteada=True)
            caja(slide, MSO_SHAPE.OVAL, cx - 5, ty + th - 4, 10, 10, WHITE, cols[k], 1.5)
        else:  # llamada abajo
            ty, th = 545, 105
            flecha(slide, cx, y + h * 0.8, cx, ty - 6, color=cols[k], ancho=1.5,
                   punta=False, punteada=True)
            caja(slide, MSO_SHAPE.OVAL, cx - 5, ty - 6, 10, 10, WHITE, cols[k], 1.5)
        cuadro_texto(slide, cx - 105, ty + 4, 210, th - 8,
                     [(des, 12, True), (f"({oe})", 11, True)], 12, color=cols[k])


# ------------------------------------------------------------------ principal
prs = Presentation(ENT)
slides = list(prs.slides)

for i, s in enumerate(slides, 1):
    if i in CONSERVAR:
        continue
    fondo_blanco(s)
    titulo_sh = None
    for sh in list(s.shapes):
        if sh.name == "NumPagina":
            borrar(sh)
        elif sh.width >= u(1300) and sh.height >= u(700):
            borrar(sh)
        elif sh.has_text_frame and sh.top <= u(80) and sh.height >= u(60) and i not in DIVISORES:
            titulo_sh = sh
    recolorear(s._element)
    poner_fuente_serif(s)

    if i in DIVISORES:
        for sh in s.shapes:
            if sh.has_text_frame and sh.text_frame.text.strip():
                sh.left, sh.width, sh.top = u(125), u(960), u(300)
                for par in sh.text_frame.paragraphs:
                    par.alignment = PP_ALIGN.CENTER
                    for r in par.runs:
                        r.font.color.rgb = DARK
                        r.font.bold = True
                        r.font.size = Pt(44)
        franjas(s)
        logo(s)
        continue

    if i == 3:  # contenido
        for sh in list(s.shapes):
            if not sh.has_text_frame:
                continue
            t = sh.text_frame.text.strip()
            if t in ("CONTENIDO", "Agenda"):
                borrar(sh)
                continue
            for par in sh.text_frame.paragraphs:
                for r in par.runs:
                    r.font.color.rgb = DARK
                    r.font.size = Pt(22)
        for sh in s.shapes:
            sh.left -= u(200)
        for sh in s.shapes:
            if sh.name.startswith("Rect") and sh.width < u(40):
                sh.fill.solid()
                sh.fill.fore_color.rgb = GOLD
        titulos(s, "CONTENIDO")
    else:
        original = titulo_sh.text_frame.text.strip()
        borrar(titulo_sh)
        if i in SECCION:
            titulos(s, SECCION[i], original)
        else:
            titulos(s, original.upper())

    if i == 6:
        planteamiento(s)
    if i == 20:
        metodologia(s)
    if i in RESALTE:
        flujo(s, 1088, 205, 168, 40, 57, 9, resalte=RESALTE[i])
    franjas(s)
    logo(s)

# Colores de las gráficas nativas (38 y 39)
for part in prs.part.package.iter_parts():
    if "/charts/" in str(part.partname) and hasattr(part, "_element"):
        recolorear(part._element)

# Nueva diapositiva: flujo completo del desarrollo, después del divisor «DESARROLLO»
nueva = prs.slides.add_slide(slides[23].slide_layout)
for ph in list(nueva.placeholders):
    borrar(ph)
fondo_blanco(nueva)
titulos(nueva, "DESARROLLO", "Flujo del sistema de control")
flujo(nueva, 470, 330, 150, 44, 63, 14, etiquetas=True)
franjas(nueva)
logo(nueva)
lst = prs.slides._sldIdLst
el = lst[-1]
lst.remove(el)
lst.insert(23, el)  # queda como diapositiva 24

# Números de página
for n, s in enumerate(prs.slides, 1):
    if n in (1, 2, 48, 49):
        continue
    numero(s, n)

prs.save(SAL)
print("guardado", SAL, len(prs.slides))
