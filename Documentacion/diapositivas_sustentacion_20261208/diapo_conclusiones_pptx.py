"""Diapositivas editables (nota 3, 8-dic-2026): conclusiones por objetivo y PPO frente al control tradicional.

Uso: python diapo_conclusiones_pptx.py Tesis_Presentacion_davidv.3.pptx {conclusiones|comparacion} SALIDA.pptx
Colores: azul = simulación / control clásico, rojo = PPO, verde = robot real / resultado.
"""
import re
import sys

from pptx import Presentation
from pptx.dml.color import RGBColor
from pptx.enum.shapes import MSO_SHAPE
from pptx.enum.text import PP_ALIGN, MSO_ANCHOR
from pptx.oxml.ns import qn
from pptx.util import Emu, Pt

ORIGEN, CUAL, SALIDA = sys.argv[1], sys.argv[2], sys.argv[3]

AZUL = RGBColor(0x00, 0x20, 0x60)
AZUL_F = RGBColor(0xE8, 0xEE, 0xF8)
ROJO = RGBColor(0xB5, 0x22, 0x2B)
ROJO_F = RGBColor(0xFB, 0xEA, 0xEA)
VERDE = RGBColor(0x1E, 0x7B, 0x3C)
VERDE_F = RGBColor(0xE7, 0xF4, 0xEA)
GRIS = RGBColor(0x55, 0x55, 0x55)
GRIS_F = RGBColor(0xF3, 0xF4, 0xF6)
TXT = RGBColor(0x1E, 0x1E, 0x1E)
BLANCO = RGBColor(0xFF, 0xFF, 0xFF)
F = "Arial"

TITULOS = {
    "conclusiones": ("Conclusiones", "Una por objetivo: lo que se logró y lo que se concluye"),
    "comparacion": ("PPO frente al control tradicional", "Ventajas, desventajas y cuándo conviene cada uno"),
}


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
        sh.text_frame.paragraphs[0].runs[0].text = TITULOS[CUAL][0]
        for r in sh.text_frame.paragraphs[0].runs[1:]:
            r.text = ""
        sh.width = I(9)
        if len(TITULOS[CUAL][0]) > 20:
            for r in sh.text_frame.paragraphs[0].runs:
                r.font.size = Pt(32)
            sh.text_frame.paragraphs[0].alignment = PP_ALIGN.LEFT
            sh.left, sh.width = I(1.19), I(9.5)
    if sh.name == "CuadroTexto 10":
        sh.text_frame.paragraphs[0].runs[0].text = TITULOS[CUAL][1]
        sh.text_frame.paragraphs[0].alignment = PP_ALIGN.LEFT
        sh.width = I(9)
        sh.text_frame.paragraphs[0].runs[0].font.size = Pt(14)
        sh.text_frame.word_wrap = True
        sh.left, sh.top, sh.height = I(1.19), I(1.27), I(0.3)


def runs(p, texto, tam, color, negrita=False, cursiva=False):
    """Texto con **negrita**, ^{superíndice} y [[color]] simples."""
    for trozo in re.split(r"(\^\{[^}]*\}|\*\*[^*]+\*\*)", texto):
        if not trozo:
            continue
        base, neg = 0, negrita
        if trozo.startswith("^{"):
            trozo, base = trozo[2:-1], 30000
        elif trozo.startswith("**"):
            trozo, neg = trozo[2:-2], True
        r = p.add_run()
        r.text = trozo
        r.font.size, r.font.bold, r.font.italic, r.font.name = Pt(tam), neg, cursiva, F
        r.font.color.rgb = color
        if base:
            r._r.get_or_add_rPr().set("baseline", str(base))


def forma(x, y, w, h, fondo=None, borde=None, tipo=MSO_SHAPE.ROUNDED_RECTANGLE, grosor=1.5, radio=0.06,
          anclaje=MSO_ANCHOR.MIDDLE):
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
    tf.margin_left = tf.margin_right = I(0.12)
    tf.margin_top = tf.margin_bottom = I(0.05)
    tf.word_wrap = True
    tf.vertical_anchor = anclaje
    return s


def parrafo(tf, primero=False):
    return tf.paragraphs[0] if primero else tf.add_paragraph()


def etiqueta(p, cual):
    col = {"sim": AZUL, "robot": VERDE, "ppo": ROJO}[cual]
    txt = {"sim": "Simulación", "robot": "Robot real", "ppo": "PPO"}[cual]
    runs(p, txt + ": ", 11.5, col, True)


def leyenda(items, anchos):
    x = 12.4 - sum(anchos)
    for (txt, col, fon), w in zip(items, anchos):
        forma(x, 1.36, 0.14, 0.14, fon, col, MSO_SHAPE.RECTANGLE, 1.0)
        s = forma(x + 0.18, 1.29, 1.3, 0.27)
        s.text_frame.margin_left = I(0)
        p = s.text_frame.paragraphs[0]
        p.alignment = PP_ALIGN.LEFT
        runs(p, txt, 9, col)
        x += w


# ------------------------------------------------------------------ conclusiones
if CUAL == "conclusiones":
    leyenda((("Simulación", AZUL, AZUL_F), ("PPO", ROJO, ROJO_F), ("Robot real", VERDE, VERDE_F)), (1.15, 0.6, 1.05))

    s = forma(0.95, 1.72, 11.45, 0.55, AZUL, None)
    p = s.text_frame.paragraphs[0]
    runs(p, "Objetivo general · cumplido y ampliado: ", 12, BLANCO, True)
    runs(p, "control PPO para 6 marchas (se pedían paso y gateo), sin caídas en simulación "
            "y con menos error que la marcha nominal en el robot real.", 11, BLANCO)

    TARJ = [
        ("OE1 · Hardware y software",
         [("robot", "PC (bucle de 30 ms) + Arduino Uno + PCA9685 → 12 servos."),
          (None, "**Protecciones:** topes, ≤ 3° por paso, apagado y parada automática."),
          ("robot", "6 marchas ejecutadas y grabadas con cámaras.")],
         "Una plataforma de bajo costo ejecuta políticas aprendidas en tiempo real, "
         "con la seguridad fuera de la red."),
        ("OE2 · Modelado cinemático y dinámico",
         [("sim", "cinemática directa e inversa (error < 10^{−12} rad) y jacobiano."),
          ("sim", "dinámica de base flotante (Lagrange) en Gazebo y MuJoCo."),
          ("robot", "servo identificado: retardo ~99 ms, zona muerta 0,5–1°, histéresis.")],
         "Sin modelar el servo, PPO no superaba la marcha nominal: el actuador es la clave del sim-to-real."),
        ("OE3 · Control con aprendizaje (PPO residual)",
         [("ppo", "corrección ±0,08 rad sobre la marcha nominal, ≤ 0,02 rad por paso."),
          ("sim", "0 caídas; viabilidad 100 % en gateo, paso y pace. Deriva: gateo 0,14 → 0,03 m, "
                  "trote 0,75 → 0,30 m."),
          ("robot", "error de seguimiento −28 % en paso y −50 % en trote.")],
         "El aprendizaje mejora la marcha sin reemplazarla y sin comprometer la seguridad."),
        ("OE4 · Evaluación de la caminata",
         [("sim", "margen estático: centro de masa 0,073 m dentro del polígono de soporte."),
          (None, "**Seguimiento:** 0,015 rad RMS en simulación · 1,2–2,4° en el robot."),
          ("robot", "repetibilidad 2–11 %; parecido robot–simulación 76–84 %.")],
         "Lo aprendido en simulación se reproduce en el robot con un parecido cercano al 80 %."),
    ]
    W, H = 5.62, 2.13
    for k, (tit, puntos, concl) in enumerate(TARJ):
        x = 0.95 + (k % 2) * (W + 0.21)
        y = 2.42 + (k // 2) * (H + 0.15)
        s = forma(x, y, W, H, GRIS_F, AZUL, grosor=1.25, anclaje=MSO_ANCHOR.TOP)
        tf = s.text_frame
        p = parrafo(tf, True)
        runs(p, tit, 13.5, AZUL, True)
        p.space_after = Pt(5)
        for cual, txt in puntos:
            p = tf.add_paragraph()
            p.space_after = Pt(4)
            p.alignment = PP_ALIGN.LEFT
            if cual:
                etiqueta(p, cual)
            runs(p, txt, 11.5, TXT)
        p = tf.add_paragraph()
        p.space_before = Pt(5)
        p.alignment = PP_ALIGN.LEFT
        runs(p, "→ " + concl, 12, VERDE, True)

# ------------------------------------------------------------------ comparación
else:
    leyenda((("PPO", ROJO, ROJO_F), ("Control clásico", AZUL, AZUL_F), ("Mejor opción", VERDE, VERDE_F)), (0.6, 1.4, 1.2))

    FILAS = [
        # aspecto, PPO, clásico, gana (p/c/None)
        ("Modelo necesario", "Simulador fiel, sin modelo analítico", "Modelo matemático explícito", "p"),
        ("Cómputo en el robot", "Muy bajo: red de 64×64 en microsegundos", "Bajo (PID); alto (MPC)", "p"),
        ("Tiempo de diseño", "Entrenamiento largo (millones de pasos)", "Rápido (PID); largo (MPC)", "c"),
        ("Robustez ante lo no modelado", "Alta, si se entrenó con esas variaciones",
         "Limitada a lo que el modelo previó", "p"),
        ("Adaptación a otro robot", "Cambiar medidas y reentrenar", "Rediseñar modelo y ganancias", "p"),
        ("Precisión de seguimiento", "Moderada: busca la recompensa", "Alta y predecible", "c"),
        ("Garantías de estabilidad", "Sin prueba formal (caja negra)", "Pruebas formales (Lyapunov)", "c"),
        ("Interpretabilidad", "Baja", "Alta: cada ganancia tiene sentido", "c"),
    ]
    X, Y, ANCHOS, HF = 0.95, 1.72, (2.15, 2.75, 2.45), 0.405
    tabla = slide.shapes.add_table(len(FILAS) + 1, 3, I(X), I(Y), I(sum(ANCHOS)),
                                   I(HF * (len(FILAS) + 1))).table
    tabla.first_row = True
    for j, w in enumerate(ANCHOS):
        tabla.columns[j].width = I(w)

    def celda(i, j, txt, fondo, color, negrita=False, tam=9.5):
        c = tabla.cell(i, j)
        c.fill.solid()
        c.fill.fore_color.rgb = fondo
        c.margin_left = c.margin_right = I(0.07)
        c.margin_top = c.margin_bottom = I(0.03)
        c.vertical_anchor = MSO_ANCHOR.MIDDLE
        tf = c.text_frame
        tf.word_wrap = True
        p = tf.paragraphs[0]
        runs(p, txt, tam, color, negrita)

    celda(0, 0, "Aspecto", GRIS, BLANCO, True, 10.5)
    celda(0, 1, "PPO", ROJO, BLANCO, True, 10.5)
    celda(0, 2, "Control clásico (PID, MPC)", AZUL, BLANCO, True, 10.5)
    for i, (asp, ppo, cla, gana) in enumerate(FILAS, start=1):
        tabla.rows[i].height = I(HF)
        celda(i, 0, asp, GRIS_F, TXT, True)
        celda(i, 1, ppo, VERDE_F if gana == "p" else BLANCO,
              VERDE if gana == "p" else TXT, gana == "p")
        celda(i, 2, cla, VERDE_F if gana == "c" else BLANCO,
              VERDE if gana == "c" else TXT, gana == "c")
    tabla.rows[0].height = I(HF)

    s = forma(X, Y + HF * (len(FILAS) + 1) + 0.06, sum(ANCHOS), 0.42)
    s.text_frame.margin_left = I(0)
    p = s.text_frame.paragraphs[0]
    runs(p, "En esta tesis, la robustez se probó ante variaciones del servo y ruido de sensores; "
            "empujones y terreno irregular quedan como trabajo futuro.", 9, GRIS, cursiva=True)

    # ventajas del método
    XV, WV = 8.55, 3.85
    s = forma(XV, 1.72, WV, 0.32)
    s.text_frame.margin_left = I(0)
    runs(s.text_frame.paragraphs[0], "LO QUE APORTA EL MÉTODO", 12, ROJO, True)
    VENT = [
        ("No requiere modelo analítico", "Solo un simulador fiel donde practicar."),
        ("Modelar el servo = sim-to-real", "Con servos ideales, las políticas fallaron."),
        ("Puede evolucionar", "Se mide el robot, se ajusta el simulador y se sigue entrenando."),
        ("Migra a otros cuadrúpedos", "Cambiar dimensiones, masas, topes y servo; reentrenar."),
        ("Escala a hexápodos u octópodos", "Más entradas y salidas, mismo actor–crítico."),
    ]
    for k, (t, d) in enumerate(VENT):
        s = forma(XV, 2.08 + k * 0.66, WV, 0.6, ROJO_F, ROJO, grosor=1.0)
        tf = s.text_frame
        tf.paragraphs[0].alignment = PP_ALIGN.LEFT
        runs(tf.paragraphs[0], t, 11, ROJO, True)
        p = tf.add_paragraph()
        p.alignment = PP_ALIGN.LEFT
        runs(p, d, 10, TXT)

    # síntesis
    s = forma(0.95, 5.88, 11.45, 0.92, VERDE_F, VERDE)
    tf = s.text_frame
    p = tf.paragraphs[0]
    runs(p, "Lo mejor de ambos: control residual.  ", 12, VERDE, True)
    runs(p, "La marcha nominal y el supervisor (clásico) dan forma, límites y seguridad; PPO aporta "
            "adaptación y robustez.", 10.5, TXT)
    p = tf.add_paragraph()
    p.space_before = Pt(3)
    runs(p, "Clásico → ", 10.5, AZUL, True)
    runs(p, "precisión y certificación (brazos industriales, sistemas bien modelados).   ", 10, TXT)
    runs(p, "PPO → ", 10.5, ROJO, True)
    runs(p, "sistemas difíciles de modelar: patas, contactos, servos con retardo.", 10, TXT)

prs.save(SALIDA)
print(SALIDA)
