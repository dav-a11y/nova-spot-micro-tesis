"""Presentación editable con TODO el contenido de Conclusiones_y_PPO_vs_control.pdf (8-dic-2026).

4 diapositivas sobre la plantilla (diap. 28 de Tesis_Presentacion_davidv.3.pptx):
  1. Conclusión general, OE1 y OE2      2. OE3 (con tabla de deriva) y OE4
  3. PPO frente al control: puntos 1-6  4. Cuadro comparativo, cuándo conviene cada uno y frase
Uso: python presentacion_conclusiones_pptx.py Tesis_Presentacion_davidv.3.pptx SALIDA.pptx
"""
import copy
import re
import sys

from pptx import Presentation
from pptx.dml.color import RGBColor
from pptx.enum.shapes import MSO_SHAPE
from pptx.enum.text import PP_ALIGN, MSO_ANCHOR
from pptx.opc.constants import RELATIONSHIP_TYPE as RT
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
GRIS_F = RGBColor(0xF3, 0xF4, 0xF6)
TXT = RGBColor(0x1E, 0x1E, 0x1E)
BLANCO = RGBColor(0xFF, 0xFF, 0xFF)
F = "Arial"
BASE = ("Rectangle 7", "CuadroTexto 9", "CuadroTexto 10", "Marcador de número de diapositiva 1")


def I(v):
    return Emu(int(v * 914400))


prs = Presentation(ORIGEN)
lista = prs.slides._sldIdLst
for i, sld in reversed(list(enumerate(list(lista)))):
    if i != 27:
        prs.part.drop_rel(sld.get(qn("r:id")))
        lista.remove(sld)
MOLDE = prs.slides[0]
for sh in list(MOLDE.shapes):
    if sh.name not in BASE:
        sh._element.getparent().remove(sh._element)
FONDO = MOLDE._element.cSld.bg
LIMPIAS = [copy.deepcopy(sh._element) for sh in MOLDE.shapes]
IMG = MOLDE.part.related_part("rId2")
slide = MOLDE
primera = True


def nueva(titulo, subtitulo, tam_titulo=None):
    """La primera usa el molde; las demás copian fondo y formas base."""
    global slide, primera
    if primera:
        primera = False
        slide = MOLDE
    else:
        slide = prs.slides.add_slide(MOLDE.slide_layout)
        for ph in list(slide.placeholders):
            ph._element.getparent().remove(ph._element)
        rid = slide.part.relate_to(IMG, RT.IMAGE)
        bg = copy.deepcopy(FONDO)
        bg.find(".//" + qn("a:blip")).set(qn("r:embed"), rid)
        slide._element.cSld.insert(0, bg)
        arbol = slide.shapes._spTree
        for el in LIMPIAS:
            arbol.append(copy.deepcopy(el))
    for sh in slide.shapes:
        if sh.name == "CuadroTexto 9":
            p = sh.text_frame.paragraphs[0]
            p.runs[0].text = titulo
            for r in p.runs[1:]:
                r.text = ""
            sh.width = I(9)
            if tam_titulo:
                for r in p.runs:
                    r.font.size = Pt(tam_titulo)
        if sh.name == "CuadroTexto 10":
            p = sh.text_frame.paragraphs[0]
            p.runs[0].text = subtitulo
            p.alignment = PP_ALIGN.LEFT
            p.runs[0].font.size = Pt(14)
            sh.width = I(9)
            sh.text_frame.word_wrap = True
            sh.left, sh.top, sh.height = I(1.19), I(1.27), I(0.3)


def runs(p, texto, tam, color, negrita=False, cursiva=False):
    """**negrita**, *cursiva* y ^{superíndice}."""
    for trozo in re.split(r"(\^\{[^}]*\}|\*\*[^*]+\*\*|\*[^*]+\*)", texto):
        if not trozo:
            continue
        base, neg, cur = 0, negrita, cursiva
        if trozo.startswith("^{"):
            trozo, base = trozo[2:-1], 30000
        elif trozo.startswith("**"):
            trozo, neg = trozo[2:-2], True
        elif trozo.startswith("*"):
            trozo, cur = trozo[1:-1], True
        r = p.add_run()
        r.text = trozo
        r.font.size, r.font.bold, r.font.italic, r.font.name = Pt(tam), neg, cur, F
        r.font.color.rgb = color
        if base:
            r._r.get_or_add_rPr().set("baseline", str(base))


def forma(x, y, w, h, fondo=None, borde=None, grosor=1.25, anclaje=MSO_ANCHOR.TOP,
          tipo=MSO_SHAPE.ROUNDED_RECTANGLE):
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
        s.adjustments[0] = 0.04
    tf = s.text_frame
    tf.margin_left = tf.margin_right = I(0.12)
    tf.margin_top = tf.margin_bottom = I(0.06)
    tf.word_wrap = True
    tf.vertical_anchor = anclaje
    return s


def bloque(s, partes, tam=10.5):
    """partes: lista de (tipo, texto). tipo: titulo, p, b (viñeta), concl."""
    tf = s.text_frame
    primero = True
    for tipo, txt in partes:
        p = tf.paragraphs[0] if primero else tf.add_paragraph()
        primero = False
        p.alignment = PP_ALIGN.LEFT
        if tipo == "titulo":
            runs(p, txt, tam + 2.5, AZUL, True)
            p.space_after = Pt(4)
        elif tipo == "titulo_rojo":
            runs(p, txt, tam + 1.5, ROJO, True)
            p.space_after = Pt(2)
        elif tipo == "b":
            runs(p, "•  " + txt, tam, TXT)
            p.space_after = Pt(2)
        elif tipo == "concl":
            p.space_before = Pt(4)
            runs(p, "Conclusión: ", tam, VERDE, True)
            runs(p, txt, tam, VERDE, True)
        else:
            runs(p, txt, tam, TXT)
            p.space_after = Pt(3)


def tabla(x, y, anchos, filas, hf, tam=9.5, cabecera=(GRIS, ROJO, AZUL), destacar=None):
    t = slide.shapes.add_table(len(filas), len(anchos), I(x), I(y), I(sum(anchos)),
                               I(hf * len(filas))).table
    for j, w in enumerate(anchos):
        t.columns[j].width = I(w)
    for i, fila in enumerate(filas):
        t.rows[i].height = I(hf)
        for j, txt in enumerate(fila):
            c = t.cell(i, j)
            c.fill.solid()
            if i == 0:
                fondo, color, neg = cabecera[min(j, len(cabecera) - 1)], BLANCO, True
            elif destacar and destacar(i, j):
                fondo, color, neg = VERDE_F, VERDE, True
            else:
                fondo, color, neg = (GRIS_F if j == 0 else BLANCO), TXT, j == 0
            c.fill.fore_color.rgb = fondo
            c.margin_left = c.margin_right = I(0.07)
            c.margin_top = c.margin_bottom = I(0.02)
            c.vertical_anchor = MSO_ANCHOR.MIDDLE
            c.text_frame.word_wrap = True
            runs(c.text_frame.paragraphs[0], txt, tam + (0.5 if i == 0 else 0), color, neg)
    return t


X0, XF = 0.95, 12.4
W2 = (XF - X0 - 0.2) / 2

# ------------------------------------------------------------ 1. general, OE1, OE2
nueva("Conclusiones", "Conclusión general y objetivos específicos 1 y 2")
s = forma(X0, 1.72, XF - X0, 0.78, AZUL_F, AZUL, anclaje=MSO_ANCHOR.MIDDLE)
bloque(s, [("p", "**Conclusión general.** Se desarrolló un sistema de control para el Nova Spot Micro que "
                 "combina una marcha nominal con una capa de aprendizaje por refuerzo (PPO residual). En "
                 "simulación mantuvo seis modos de locomoción sin caídas. En el robot real, suspendido durante "
                 "las pruebas, ejecutó esas mismas marchas y en las pruebas controladas redujo el error de "
                 "seguimiento frente a la marcha nominal. Se cumple el objetivo general y se supera el alcance "
                 "inicial, que solo pedía paso y gateo.")], 10.5)

s = forma(X0, 2.62, W2, 4.18, GRIS_F, AZUL)
bloque(s, [
    ("titulo", "OE1 · Hardware y software"),
    ("p", "Se construyó una plataforma de control completa con dos partes:"),
    ("b", "Un PC que ejecuta el bucle de control cada 30 ms."),
    ("b", "Un Arduino Uno que actúa como interfaz de entrada y salida con protecciones: gobierna los "
          "12 servos MG996R a través del PCA9685 y lee los sensores de 9 articulaciones."),
    ("p", "Protecciones:"),
    ("b", "Topes medidos en cada articulación."),
    ("b", "Un cambio máximo de 3° por paso."),
    ("b", "Un apagado con una sola orden."),
    ("b", "Una parada automática si el robot no se mueve mientras la orden cambia."),
    ("p", "Con esta plataforma se ejecutaron y registraron, con cámaras sincronizadas, las seis marchas "
          "en el robot suspendido."),
    ("concl", "una arquitectura de bajo costo, PC más Arduino, basta para ejecutar en tiempo real "
              "políticas aprendidas sobre un cuadrúpedo de 12 grados de libertad, siempre que la seguridad "
              "la garantice una capa independiente del aprendizaje."),
], 11)

s = forma(X0 + W2 + 0.2, 2.62, W2, 4.18, GRIS_F, AZUL)
bloque(s, [
    ("titulo", "OE2 · Modelado cinemático y dinámico"),
    ("p", "Se formularon y comprobaron estos modelos:"),
    ("b", "La cinemática directa e inversa, con un error de ida y vuelta menor que 10^{−12} rad."),
    ("b", "El jacobiano de cada pata."),
    ("b", "La dinámica de base flotante por Lagrange, con una matriz de masa simétrica y definida positiva."),
    ("p", "El mismo modelo del robot se generó para Gazebo y para MuJoCo. El aporte más importante fue "
          "**identificar el actuador real**: un retardo de unos 99 ms, una zona muerta de 0,5 a 1° y una "
          "histéresis de 0,6 a 1,5°."),
    ("concl", "un modelo geométrico y dinámico exacto no basta; también hay que modelar el actuador. Las "
              "primeras políticas, entrenadas con servos ideales, no superaron a la marcha nominal y se "
              "rechazaron. Solo después de incluir el servo identificado, las políticas mejoraron a la "
              "marcha nominal."),
], 11.5)

# ------------------------------------------------------------ 2. OE3, OE4
nueva("Conclusiones", "Objetivos específicos 3 y 4")
s = forma(X0, 1.72, W2, 5.08, GRIS_F, AZUL)
bloque(s, [
    ("titulo", "OE3 · Control con aprendizaje automático"),
    ("p", "Se diseñó una capa PPO residual: la marcha nominal da la forma del movimiento y la política "
          "suma correcciones pequeñas y suaves:"),
    ("b", "Como máximo ±0,08 rad."),
    ("b", "Un cambio de como máximo 0,02 rad por paso."),
    ("p", "En simulación, ninguna política se cayó. La viabilidad fue del 100 % en gateo, paso y pace, "
          "del 95 % en carrera y del 60 % en trote y galope. La deriva frente a la marcha nominal bajó así:"),
], 10.5)
tabla(X0 + 0.9, 3.72, (1.6, 1.4, 1.4),
      [["Marcha", "Nominal", "PPO"], ["Gateo", "0,14 m", "0,03 m"], ["Paso", "0,22 m", "0,07 m"],
       ["Trote", "0,75 m", "0,30 m"], ["Pace", "0,58 m", "0,22 m"]],
      0.3, 10, cabecera=(GRIS, AZUL, ROJO), destacar=lambda i, j: j == 2)
s = forma(X0 + 0.02, 5.32, W2 - 0.04, 1.45)
bloque(s, [
    ("p", "En el robot suspendido, la corrección aprendida redujo el error de seguimiento hasta un 28 % "
          "en paso y un 50 % en trote."),
    ("concl", "la estrategia residual consigue estabilidad y continuidad sin renunciar a la seguridad. "
              "El aprendizaje mejora la marcha, pero no la reemplaza, y el robot nunca queda en manos de "
              "una red sin límites."),
], 10.5)

s = forma(X0 + W2 + 0.2, 1.72, W2, 5.08, GRIS_F, AZUL)
bloque(s, [
    ("titulo", "OE4 · Evaluación de la caminata"),
    ("p", "Las tres pruebas definidas se aplicaron así:"),
    ("b", "**Margen de estabilidad estática:** con cuatro apoyos, el centro de masa queda 0,073 m dentro "
          "del polígono de soporte (en simulación)."),
    ("b", "**Seguimiento articular:** el error RMS fue de 0,015 rad en MuJoCo, y la puntuación de error "
          "en el robot estuvo entre 1,2 y 2,4°."),
    ("b", "**Repetibilidad:** en Gazebo, la desviación del avance fue de 0,000621 m por ciclo; en el "
          "robot, las repeticiones variaron entre un 2 y un 11 %."),
    ("p", "Además, el índice de parecido entre el robot y la simulación estuvo entre el 76 y el 84 % "
          "(no se calculó para el pace)."),
    ("concl", "lo aprendido en simulación se reproduce en el robot con un parecido cercano al 80 %. Eso "
              "valida el enfoque sim-to-real en la parte cinemática; la parte dinámica quedó validada en "
              "simulación."),
], 12.5)

# ------------------------------------------------------------ 3. PPO puntos 1-6
nueva("PPO frente al control tradicional", "Qué aporta el aprendizaje por refuerzo en esta tesis", 30)
PUNTOS = [
    ("1. No requiere un modelo analítico para diseñar el controlador",
     "En el control clásico hay que obtener el modelo, linealizarlo, calcular las ganancias y ajustarlas a "
     "mano. Con PPO, la política aprende la corrección por prueba y error dentro del simulador. "
     "*Matiz:* sí necesita un simulador fiel; el modelo se usa para que la política practique, no para "
     "calcular la ley de control."),
    ("2. Por qué sirvió modelar los servos",
     "La política solo aprende lo que ve en el simulador. Con servos ideales aprendió a corregir un robot "
     "que no existe, y esas políticas se rechazaron. Al incluir retardo, zona muerta, histéresis y la "
     "aleatorización del retardo y del ruido de sensores, practicó con motores como los reales y funciona "
     "en el robot sin reentrenar. **Este es el puente sim-to-real de la tesis.**"),
    ("3. Puede evolucionar",
     "Si cambia el robot (otro servo, más peso, una pata reparada), no hay que rediseñar el controlador: "
     "basta con actualizar el simulador con las nuevas medidas y seguir entrenando a partir de la política "
     "actual. El sistema mejora con cada nueva medición del robot."),
    ("4. Se puede migrar a otros cuadrúpedos",
     "Cambiar las dimensiones de las patas (aquí 35, 108 y 155 mm), las masas y los topes en el modelo; "
     "identificar sus actuadores; ajustar la marcha nominal y volver a entrenar. El código, la recompensa "
     "y la arquitectura se reutilizan; los pesos de la red no: hay que reentrenar (≈ 1 a 2 millones de "
     "pasos simulados)."),
    ("5. Se puede escalar a hexápodos u octópodos",
     "Aumentar las entradas (más ángulos articulares y fases) y las salidas (una corrección por "
     "articulación nueva) y definir la marcha nominal correspondiente, por ejemplo el trípode en un "
     "hexápodo. La estructura actor–crítico se mantiene; el entrenamiento crece con el número de "
     "articulaciones y necesitará redes más grandes y más pasos."),
    ("6. Robustez",
     "Se entrenó con variaciones de retardo, de ganancia del servo y de ruido en los sensores, así que "
     "tolera condiciones que un controlador de ganancias fijas no prevé; eso explica la menor deriva. "
     "*En esta tesis* la robustez se midió frente al actuador y los sensores; empujones y terreno "
     "irregular quedan como trabajo futuro. La literatura reporta que el RL supera al control clásico ante "
     "perturbaciones cuando se entrena con ellas."),
]
HP = 1.62
for k, (t, d) in enumerate(PUNTOS):
    x = X0 + (k % 2) * (W2 + 0.2)
    y = 1.72 + (k // 2) * (HP + 0.09)
    s = forma(x, y, W2, HP, ROJO_F, ROJO, grosor=1.0)
    bloque(s, [("titulo_rojo", t), ("p", d)], 10.5)

# ------------------------------------------------------------ 4. comparación
nueva("PPO frente al control tradicional", "Comparación y cuándo conviene cada uno", 30)
FILAS = [
    ["Aspecto", "PPO (aprendizaje por refuerzo)", "Control tradicional (PID, MPC, ZMP)"],
    ["Modelo necesario", "Un simulador fiel, no un modelo analítico", "Un modelo matemático explícito"],
    ["Diseño", "Se diseña la recompensa y se entrena", "Se diseñan y ajustan las ganancias a mano"],
    ["Cómputo en el robot", "Muy bajo: red 64×64 en microsegundos", "Bajo en PID; alto en MPC"],
    ["Tiempo de diseño", "Entrenamiento largo (horas, millones de pasos)", "Rápido en PID; largo en MPC"],
    ["Robustez ante lo no modelado", "Alta, si se entrenó con esas variaciones", "Limitada a lo que el modelo previó"],
    ["Adaptación a otro robot", "Cambiar medidas y reentrenar", "Rediseñar el modelo y las ganancias"],
    ["Precisión de seguimiento", "Moderada: busca la recompensa, no error cero", "Alta y predecible"],
    ["Garantías de estabilidad", "No hay prueba formal (caja negra)", "Pruebas formales (Lyapunov, márgenes)"],
    ["Interpretabilidad", "Baja: difícil explicar por qué hace algo", "Alta: cada ganancia tiene significado"],
    ["Riesgos", "Brecha sim-to-real y comportamientos inesperados", "Falla si la realidad se aleja del modelo"],
]
GANA = {1: 1, 3: 1, 4: 2, 5: 1, 6: 1, 7: 2, 8: 2, 9: 2}
tabla(X0, 1.72, (1.85, 2.9, 2.85), FILAS, 0.355, 9,
      destacar=lambda i, j: GANA.get(i) == j)
s = forma(X0, 1.72 + 0.355 * 11 + 0.02, 7.6, 0.28)
s.text_frame.margin_left = I(0)
runs(s.text_frame.paragraphs[0], "En verde, la mejor opción en cada aspecto.", 9, VERDE, cursiva=True)

XC, WC = X0 + 7.6 + 0.2, XF - X0 - 7.6 - 0.2
s = forma(XC, 1.72, WC, 0.3)
s.text_frame.margin_left = I(0)
runs(s.text_frame.paragraphs[0], "¿CUÁNDO CONVIENE CADA UNO?", 12, AZUL, True)
CUANDO = [
    (AZUL, AZUL_F, "Control tradicional",
     "Cuando se necesita precisión, certificación o explicar cada acción: brazos industriales, "
     "posicionamiento fino, sistemas bien modelados y lineales."),
    (ROJO, ROJO_F, "PPO",
     "Cuando el sistema es difícil de modelar (contactos, servos con retardo y zona muerta), hay "
     "incertidumbre o se quiere llevar el método a otros robots. La locomoción con patas es ese caso."),
    (VERDE, VERDE_F, "Lo mejor de ambos: esta tesis",
     "Enfoque residual: la marcha nominal y el supervisor aportan estructura, límites y seguridad; PPO, "
     "adaptación y robustez. Si la red falla, la corrección acotada (±0,08 rad) y el supervisor impiden "
     "que el robot haga algo peligroso."),
]
y = 2.08
for col, fon, t, d in CUANDO:
    h = 1.12 if col != VERDE else 1.42
    s = forma(XC, y, WC, h, fon, col, grosor=1.0)
    tf = s.text_frame
    p = tf.paragraphs[0]
    p.alignment = PP_ALIGN.LEFT
    runs(p, t, 10.5, col, True)
    p = tf.add_paragraph()
    p.alignment = PP_ALIGN.LEFT
    runs(p, d, 9.5, TXT)
    y += h + 0.08

s = forma(X0, 6.03, XF - X0, 0.77, GRIS_F, GRIS, grosor=0.75, anclaje=MSO_ANCHOR.MIDDLE)
p = s.text_frame.paragraphs[0]
p.alignment = PP_ALIGN.LEFT
runs(p, "Frase para la sustentación: ", 10.5, AZUL, True)
runs(p, "«PPO no reemplaza al control clásico: lo complementa. La marcha nominal garantiza la forma y la "
        "seguridad, y la política aprende a corregir lo que el modelo no captura, como el retardo de los "
        "servos. Como solo necesita un simulador fiel, el mismo método se puede llevar a otro cuadrúpedo, "
        "o incluso a un hexápodo, cambiando las dimensiones y reentrenando.»", 10, TXT, cursiva=True)

prs.save(SALIDA)
print(SALIDA)
