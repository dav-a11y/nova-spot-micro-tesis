"""Diapositiva editable: diagrama de flujo del firmware del Arduino Uno (8-dic-2026).

Basado en 02_Hardware/Firmware_y_sistemas_embebidos/firmware_local_20261119/movimiento_suspendido_11_servos_20261119_final.ino:
arranque, espera de comandos del PC, modo caminata con protecciones y lectura de sensores.
Azul = comunicación con el PC, rojo = protecciones, verde = motores y sensores.
Uso: python diapo_firmware_pptx.py Tesis_Presentacion_davidv.3.pptx Diapositiva_firmware.pptx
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
        sh.text_frame.paragraphs[0].runs[0].text = "Firmware del Arduino"
        for r in sh.text_frame.paragraphs[0].runs[1:]:
            r.text = ""
    if sh.name == "CuadroTexto 10":
        sh.text_frame.paragraphs[0].runs[0].text = "No genera la señal del servo: recibe órdenes, las protege, las ejecuta y mide"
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
    if texto:
        e = etiqueta(x + 0.05, y + 0.01, w - 0.1, 0.21, texto, color, tam, PP_ALIGN.LEFT, cursiva=False)
        e.text_frame.paragraphs[0].runs[0].font.bold = negrita


def union(x, y):
    forma(x - 0.045, y - 0.045, 0.09, 0.09, GRIS, None, MSO_SHAPE.OVAL)


FONDO_A = RGBColor(0xF7, 0xF8, 0xFC)
FONDO_R = RGBColor(0xFC, 0xF4, 0xF4)
FONDO_V = RGBColor(0xF4, 0xF9, 0xF5)

# leyenda de colores (a la derecha del subtítulo)
for k, (txt, col, fon) in enumerate((("PC", AZUL, AZUL_F), ("Protección", ROJO, ROJO_F),
                                     ("Motores y sensores", VERDE, VERDE_F))):
    x = 8.75 + [0, 0.5, 1.4][k]
    forma(x, 1.33, 0.14, 0.14, fon, col, MSO_SHAPE.RECTANGLE, 1.0)
    etiqueta(x + 0.16, 1.29, [0.35, 0.8, 1.3][k], 0.22, txt, col, 8, PP_ALIGN.LEFT, cursiva=False)

# =============================================================== 1. arranque y espera de comandos
marco(0.92, 1.62, 2.86, 5.12, "ARRANQUE · setup()", AZUL, FONDO_A)
CA, WA = 2.35, 2.5
s1 = nodo("t", CA, 1.92, 1.1, 0.26, "Encender", None, AZUL, AZUL_F, 8.5)
s2 = nodo("p", CA, 2.3, WA, 0.4, "Configurar", "puerto serie · PCA9685 50 Hz · MUX", VERDE, VERDE_F)
s3 = nodo("p", CA, 2.82, WA, 0.4, "Leer memoria EEPROM", "encoders malos · compensación coxas", ROJO, ROJO_F)
s4 = nodo("d", CA, 3.33, 1.55, 0.46, "¿Bus I2C libre?", None, ROJO, ROJO_F, 8.5)
s4n = nodo("p", 3.35, 3.85, 0.7, 0.36, "Liberar", "el bus", ROJO, BLANCO, 8)
s5 = nodo("p", CA, 3.92, 1.45, 0.38, "Salidas apagadas", "arranca sin fuerza", ROJO, ROJO_F, 8.5)
for a, b in ((s1, s2), (s2, s3), (s3, s4), (s4, s5)):
    linea(CA, a["bot"], CA, b["top"], AZUL)
si_no(CA + 0.02, s4["bot"] - 0.05, "Sí")
recorrido([(s4["der"], s4["mid"]), (s4n["cx"], s4["mid"]), (s4n["cx"], s4n["top"])], ROJO)
si_no(s4["der"] - 0.08, s4["mid"] - 0.23, "No")
linea(s4n["izq"], s4n["mid"], s5["der"], s4n["mid"], ROJO)

marco(0.98, 4.45, 2.74, 2.23, "ESPERAR · loop()", AZUL, None, 8, True)
w1 = nodo("p", CA, 4.75, WA, 0.4, "Enviar datos al PC", "cada 100 ms: órdenes y sensores", AZUL, AZUL_F)
w2 = nodo("d", CA, 5.3, 1.8, 0.52, "¿Llegó un", "comando?", AZUL, AZUL_F, 8.5)
w3 = nodo("p", CA, 6.0, WA, 0.4, "Leer la letra", "y ejecutar su rutina", AZUL, AZUL_F)
linea(CA, s5["bot"], CA, w1["top"], AZUL)
linea(CA, w1["bot"], CA, w2["top"], AZUL)
linea(CA, w2["bot"], CA, w3["top"], AZUL)
si_no(CA + 0.02, w2["bot"] - 0.05, "Sí")
recorrido([(w2["izq"], w2["mid"]), (1.06, w2["mid"]), (1.06, w1["mid"]), (w1["izq"], w1["mid"])], AZUL)
si_no(1.1, w2["mid"] - 0.23, "No")

# =============================================================== 2. comandos
marco(3.92, 1.62, 2.9, 5.12, "COMANDOS DEL PC · una letra", AZUL, FONDO_A)
CB, WB = 5.37, 2.6
cmds = [
    ("x", "Apagar todo", "parada inmediata, en cualquier momento", ROJO, ROJO_F),
    ("p · &", "Postura de reposo", "las 12 articulaciones a su base", VERDE, VERDE_F),
    ("c · a · f · % · !", "Calibrar e identificar", "una articulación ±10° y medir", VERDE, VERDE_F),
    ("^ · ? · ~", "Revisar el bus I2C", "y la lista de encoders malos", ROJO, ROJO_F),
    ("*", "Compensación de coxas", "variante 0–5 en EEPROM", AZUL, AZUL_F),
]
y = 1.95
cajas = []
for letra, titulo, det, col, fon in cmds:
    n = nodo("p", CB, y, WB, 0.46, f"«{letra}»  {titulo}", det, col, fon, 8.5)
    cajas.append(n)
    y += 0.58
cam = nodo("p", CB, y + 0.05, WB, 0.56, "«@ · + · $»  MODO CAMINATA",
           "el PC manda los ángulos de la marcha (+ incluye coxas)", AZUL, AZUL_F, 9)
cajas.append(cam)
# reparto desde «leer la letra»: bus vertical a la izquierda de las cajas
XB = 4.0
recorrido([(w3["der"], w3["mid"]), (XB, w3["mid"]), (XB, cajas[0]["mid"]), (cajas[0]["izq"], cajas[0]["mid"])], AZUL)
for n in cajas[1:]:
    linea(XB, n["mid"], n["izq"], n["mid"], AZUL)
union(XB, w3["mid"])
etiqueta(4.0, 6.22, 2.75, 0.42, "Al terminar cada rutina vuelve a esperar comandos", GRIS, 8)

# =============================================================== 3. modo caminata
marco(6.96, 1.62, 3.62, 5.12, "MODO CAMINATA · modoStreaming()", VERDE, FONDO_V)
CC, WC = 8.45, 2.3
m1 = nodo("p", CC, 1.92, WC, 0.38, "Llevar las 12 articulaciones", "a su base, una por una", VERDE, VERDE_F)
marco(7.02, 2.4, 3.5, 4.28, "", VERDE, None, 8, False)
etiqueta(9.1, 2.42, 1.4, 0.2, "Repetir cada 30 ms", VERDE, 8, PP_ALIGN.RIGHT, cursiva=False)
m2 = nodo("d", CC, 2.66, 1.7, 0.5, "¿Llegó orden", "en 300 ms?", AZUL, AZUL_F, 8.5)
m2n = nodo("p", 10.1, 2.66, 0.78, 0.5, "Soltar patas", "y salir", ROJO, BLANCO, 8)
m3 = nodo("d", CC, 3.26, 1.7, 0.5, "¿12 ángulos", "válidos?", AZUL, AZUL_F, 8.5)
m4 = nodo("p", CC, 3.88, WC, 0.62, "PROTEGER CADA ORDEN",
          "±45° de la base · máx. 3° por orden · topes medidos por canal · coxa 3 ≤ 70°", ROJO, ROJO_F, 8.5)
m5 = nodo("p", CC, 4.62, WC, 0.38, "Corregir caída de coxas", "con su potenciómetro, máx. ±6°", ROJO, ROJO_F, 8.5)
m6 = nodo("p", CC, 5.12, WC, 0.38, "Enviar ángulos al PCA9685", "él genera el PWM de los servos", VERDE, VERDE_F, 8.5)
m7 = nodo("p", CC, 5.62, WC, 0.38, "Leer sensores", "potenciómetros (MUX) · encoders (TCA)", VERDE, VERDE_F, 8.5)
m8 = nodo("p", CC, 6.12, WC, 0.38, "Responder al PC", "línea «R» con las lecturas", AZUL, AZUL_F, 8.5)
linea(CC, m1["bot"], CC, m2["top"], VERDE)
for a, b in ((m2, m3), (m3, m4), (m4, m5), (m5, m6), (m6, m7), (m7, m8)):
    linea(CC, a["bot"], CC, b["top"], AZUL if a in (m2, m3) else VERDE)
si_no(CC + 0.02, m2["bot"] - 0.05, "Sí")
si_no(CC + 0.02, m3["bot"] - 0.05, "Sí")
linea(m2["der"], m2["mid"], m2n["izq"], m2["mid"], ROJO)
si_no(m2["der"] - 0.02, m2["mid"] - 0.23, "No")
# no válida: se descarta y se espera la siguiente
recorrido([(m3["izq"], m3["mid"]), (7.3, m3["mid"]), (7.3, m2["mid"] - 0.08), (m2["izq"] + 0.06, m2["mid"] - 0.08)], AZUL)
si_no(7.32, m3["mid"] - 0.23, "No")
# repetir
recorrido([(m8["izq"], m8["mid"]), (7.1, m8["mid"]), (7.1, 2.5), (CC, 2.5), (CC, m2["top"])], VERDE)
union(CC, 2.5)
# encoder que cuelga el bus
m7s = nodo("p", 10.1, 5.42, 0.78, 0.78, "¿Bus colgado?", "liberarlo y reenviar órdenes", ROJO, BLANCO, 7.5)
linea(m7["der"], m7["mid"], m7s["izq"], m7["mid"], ROJO)
# entrada desde el comando de caminata; salida de «soltar patas» vuelve a esperar comandos
recorrido([(cam["der"], cam["mid"]), (6.89, cam["mid"]), (6.89, m1["mid"]), (m1["izq"], m1["mid"])], AZUL)
etiqueta(9.65, 3.18, 0.9, 0.22, "«x» también sale", GRIS, 7.5)

# =============================================================== 4. dónde está cada cosa
nota = forma(0.92, 6.8, 9.66, 0.4, RGBColor(0xFF, 0xFF, 0xFF), GRIS, grosor=1.0, radio=0.1)
tf = nota.text_frame
p = tf.paragraphs[0]
p.alignment = PP_ALIGN.LEFT
runs(p, "Modelo del servo (retardo y zona muerta): ", 8.5, ROJO, True)
runs(p, "no está en el firmware; está en el simulador del PC, entrenar_ppo_real.py → NovaRealEnv.step(). ", 8.5, TXT)
runs(p, "Firmware: ", 8.5, VERDE, True)
runs(p, "02_Hardware/Firmware_y_sistemas_embebidos/firmware_local_20261119/  ·  topes en escribirServo()  ·  bus en recuperarBus()", 8.5, TXT)

prs.save(SALIDA)
print(SALIDA)
