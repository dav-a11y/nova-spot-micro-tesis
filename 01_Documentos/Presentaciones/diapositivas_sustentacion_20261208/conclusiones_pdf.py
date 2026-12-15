import sys
from reportlab.lib.pagesizes import letter
from reportlab.platypus import (SimpleDocTemplate, Paragraph, Spacer, Table, TableStyle,
                                PageBreak, KeepTogether)
from reportlab.lib.styles import ParagraphStyle
from reportlab.lib import colors
from reportlab.lib.units import cm
from reportlab.pdfbase import pdfmetrics
from reportlab.pdfbase.ttfonts import TTFont

D = "/usr/share/fonts/truetype/dejavu/"
pdfmetrics.registerFont(TTFont("DV", D + "DejaVuSans.ttf"))
pdfmetrics.registerFont(TTFont("DVB", D + "DejaVuSans-Bold.ttf"))
pdfmetrics.registerFont(TTFont("DVI", D + "DejaVuSans-Oblique.ttf"))
pdfmetrics.registerFont(TTFont("DVBI", D + "DejaVuSans-BoldOblique.ttf"))
from reportlab.lib.fonts import addMapping
addMapping("DV", 0, 0, "DV"); addMapping("DV", 1, 0, "DVB")
addMapping("DV", 0, 1, "DVI"); addMapping("DV", 1, 1, "DVBI")

AZUL = colors.HexColor("#1F3A68")
GRIS = colors.HexColor("#F2F4F7")
LINEA = colors.HexColor("#C9D1DC")

body = ParagraphStyle("b", fontName="DV", fontSize=10, leading=14.5, spaceAfter=6, alignment=4)
bullet = ParagraphStyle("bl", parent=body, leftIndent=14, bulletIndent=4, spaceAfter=3, alignment=0)
h1 = ParagraphStyle("h1", fontName="DVB", fontSize=15, leading=19, textColor=AZUL,
                    spaceBefore=10, spaceAfter=8)
h2 = ParagraphStyle("h2", fontName="DVB", fontSize=11.5, leading=15, textColor=AZUL,
                    spaceBefore=8, spaceAfter=4)
title = ParagraphStyle("t", fontName="DVB", fontSize=19, leading=24, textColor=AZUL, spaceAfter=4)
sub = ParagraphStyle("s", fontName="DV", fontSize=10, leading=13, textColor=colors.HexColor("#555555"),
                     spaceAfter=14)
cell = ParagraphStyle("c", fontName="DV", fontSize=8.8, leading=11.5)
cellb = ParagraphStyle("cb", parent=cell, fontName="DVB", textColor=colors.white)
quote = ParagraphStyle("q", parent=body, fontName="DVI", leftIndent=10, rightIndent=10,
                       backColor=GRIS, borderPadding=8, spaceBefore=6, spaceAfter=12)

P = lambda t, s=body: Paragraph(t, s)
B = lambda t: Paragraph(t, bullet, bulletText="•")


def tabla(filas, anchos):
    data = [[Paragraph(c, cellb) for c in filas[0]]] + \
           [[Paragraph(c, cell) for c in f] for f in filas[1:]]
    t = Table(data, colWidths=anchos, repeatRows=1)
    t.setStyle(TableStyle([
        ("BACKGROUND", (0, 0), (-1, 0), AZUL),
        ("ROWBACKGROUNDS", (0, 1), (-1, -1), [colors.white, GRIS]),
        ("GRID", (0, 0), (-1, -1), 0.4, LINEA),
        ("VALIGN", (0, 0), (-1, -1), "TOP"),
        ("TOPPADDING", (0, 0), (-1, -1), 4), ("BOTTOMPADDING", (0, 0), (-1, -1), 4),
    ]))
    return t


s = []
s += [P("Conclusiones y alcance del control PPO", title),
      P("Nova Spot Micro · Texto de apoyo para la tesis y la sustentación · 8 de diciembre de 2026", sub)]

s.append(P("1. Conclusiones por objetivo", h1))

s += [P("Conclusión general", h2),
      P("Se desarrolló un sistema de control para el Nova Spot Micro que combina una marcha nominal "
        "con una capa de aprendizaje por refuerzo (PPO residual). En simulación, este sistema mantuvo "
        "seis modos de locomoción sin caídas. En el robot real, que estuvo suspendido durante las "
        "pruebas, ejecutó esas mismas marchas y en las pruebas controladas redujo el error de "
        "seguimiento frente a la marcha nominal. Con esto se cumple el objetivo general y se supera "
        "el alcance inicial, que solo pedía paso y gateo.")]

s += [P("OE1. Hardware y software", h2),
      P("Se construyó una plataforma de control completa con dos partes:"),
      B("Un PC que ejecuta el bucle de control cada 30 ms."),
      B("Un Arduino Uno que actúa como interfaz de entrada y salida con protecciones. Gobierna los "
        "12 servos MG996R a través del PCA9685 y lee los sensores de 9 articulaciones."),
      Spacer(1, 4),
      P("Las protecciones fueron estas:"),
      B("Topes medidos en cada articulación."),
      B("Un cambio máximo de 3° por paso."),
      B("Un apagado con una sola orden."),
      B("Una parada automática si el robot no se mueve mientras la orden cambia."),
      Spacer(1, 4),
      P("Con esta plataforma se ejecutaron y registraron, con cámaras sincronizadas, las seis marchas "
        "en el robot suspendido. <b>Conclusión:</b> una arquitectura de bajo costo, PC más Arduino, "
        "basta para ejecutar en tiempo real políticas aprendidas sobre un cuadrúpedo de 12 grados de "
        "libertad, siempre que la seguridad la garantice una capa independiente del aprendizaje.")]

s += [P("OE2. Modelado cinemático y dinámico", h2),
      P("Se formularon y comprobaron estos modelos:"),
      B("La cinemática directa e inversa, con un error de ida y vuelta menor que 10<super>−12</super> rad."),
      B("El jacobiano de cada pata."),
      B("La dinámica de base flotante por Lagrange, con una matriz de masa simétrica y definida positiva."),
      Spacer(1, 4),
      P("El mismo modelo del robot se generó para Gazebo y para MuJoCo. Sin embargo, el aporte más "
        "importante fue <b>identificar el actuador real</b>: un retardo de unos 99 ms, una zona muerta "
        "de 0,5 a 1° y una histéresis de 0,6 a 1,5°. <b>Conclusión:</b> un modelo geométrico y "
        "dinámico exacto no basta; también hay que modelar el actuador. Las primeras políticas, "
        "entrenadas con servos ideales, no superaron a la marcha nominal y se rechazaron. Solo después "
        "de incluir el servo identificado, las políticas mejoraron a la marcha nominal.")]

s += [P("OE3. Estrategia de control con aprendizaje automático", h2),
      P("Se diseñó una capa PPO residual. Con ella, la marcha nominal da la forma del movimiento y la "
        "política suma correcciones pequeñas y suaves:"),
      B("Como máximo ±0,08 rad."),
      B("Un cambio de como máximo 0,02 rad por paso."),
      Spacer(1, 4),
      P("En simulación, ninguna política se cayó. La viabilidad fue del 100 % en gateo, paso y pace, "
        "del 95 % en carrera y del 60 % en trote y galope. La deriva frente a la marcha nominal bajó así:"),
      tabla([["Marcha", "Nominal", "PPO"],
             ["Gateo", "0,14 m", "0,03 m"], ["Paso", "0,22 m", "0,07 m"],
             ["Trote", "0,75 m", "0,30 m"], ["Pace", "0,58 m", "0,22 m"]],
            [4 * cm, 3 * cm, 3 * cm]),
      Spacer(1, 8),
      P("En el robot suspendido, la corrección aprendida redujo el error de seguimiento hasta un 28 % "
        "en paso y un 50 % en trote. <b>Conclusión:</b> la estrategia residual consigue estabilidad y "
        "continuidad sin renunciar a la seguridad. El aprendizaje mejora la marcha, pero no la "
        "reemplaza, y el robot nunca queda en manos de una red sin límites.")]

s += [P("OE4. Evaluación de la caminata", h2),
      P("Las tres pruebas definidas se aplicaron así:"),
      B("<b>Margen de estabilidad estática:</b> con cuatro apoyos, el centro de masa queda 0,073 m "
        "dentro del polígono de soporte (en simulación)."),
      B("<b>Seguimiento articular:</b> el error RMS fue de 0,015 rad en MuJoCo, y la puntuación de "
        "error en el robot estuvo entre 1,2 y 2,4°."),
      B("<b>Repetibilidad:</b> en Gazebo, la desviación del avance fue de 0,000621 m por ciclo; en el "
        "robot, las repeticiones variaron entre un 2 y un 11 %."),
      Spacer(1, 4),
      P("Además, el índice de parecido entre el robot y la simulación estuvo entre el 76 y el 84 % "
        "(no se calculó para el pace). <b>Conclusión:</b> lo aprendido en simulación se reproduce en "
        "el robot con un parecido cercano al 80 %. Eso valida el enfoque sim-to-real en la parte "
        "cinemática; la parte dinámica quedó validada en simulación.")]

s.append(PageBreak())
s.append(P("2. PPO frente al control tradicional", h1))

secs = [
    ("1. No requiere un modelo analítico para diseñar el controlador",
     "En el control clásico hay que obtener el modelo, linealizarlo, calcular las ganancias y "
     "ajustarlas a mano. Con PPO, la política aprende la corrección por prueba y error dentro del "
     "simulador. <i>Matiz importante:</i> sí necesita un simulador fiel. El modelo se usa para que la "
     "política practique, no para calcular la ley de control."),
    ("2. Por qué sirvió modelar los servos",
     "La política solo aprende lo que ve en el simulador. Con servos ideales aprendió a corregir un "
     "robot que no existe, y esas políticas se rechazaron. Al incluir el retardo, la zona muerta, la "
     "histéresis y la aleatorización del retardo y del ruido de los sensores, practicó con motores "
     "como los reales. Por eso la política funciona en el robot sin volver a entrenarla. <b>Este es el "
     "puente sim-to-real de la tesis.</b>"),
    ("3. Puede evolucionar",
     "Si cambia el robot (otro servo, más peso, una pata reparada), no hay que rediseñar el "
     "controlador. Basta con actualizar el simulador con las nuevas medidas y seguir entrenando a "
     "partir de la política actual. El sistema mejora con cada nueva medición del robot."),
]
for t, x in secs:
    s += [P(t, h2), P(x)]

s += [P("4. Se puede migrar a otros cuadrúpedos", h2),
      P("El método no depende del Spot Micro. Para llevarlo a otro cuadrúpedo hay que:"),
      B("Cambiar las dimensiones de las patas (aquí 35, 108 y 155 mm), las masas y los topes en el modelo."),
      B("Identificar sus actuadores."),
      B("Ajustar la marcha nominal."),
      B("Volver a entrenar."),
      Spacer(1, 4),
      P("El código de entrenamiento, la recompensa y la arquitectura se reutilizan. Lo que no se "
        "transfiere directamente son los pesos de la red: hay que reentrenar, y eso toma alrededor de "
        "1 a 2 millones de pasos simulados.")]

s += [P("5. Se puede escalar a hexápodos u octópodos", h2),
      P("Hay que aumentar las entradas (más ángulos articulares y fases) y las salidas (una corrección "
        "por cada articulación nueva) y definir la marcha nominal correspondiente, por ejemplo el "
        "trípode en un hexápodo. La estructura actor–crítico se mantiene. El costo es que el "
        "entrenamiento crece con el número de articulaciones y probablemente necesitará redes más "
        "grandes y más pasos.")]

s += [P("6. Robustez", h2),
      P("La política se entrenó con variaciones de retardo, de ganancia del servo y de ruido en los "
        "sensores. Así aprende a tolerar condiciones que un controlador de ganancias fijas no prevé, y "
        "eso explica la menor deriva frente a la marcha nominal. <i>Para ser honestos con la "
        "evidencia:</i> en esta tesis la robustez se midió frente a variaciones del actuador y de los "
        "sensores. No se probó con empujones ni con terrenos irregulares, así que eso queda como "
        "trabajo futuro. La literatura sí reporta que el aprendizaje por refuerzo supera al control "
        "clásico ante perturbaciones externas cuando se entrena con ellas.")]

s.append(P("Comparación", h2))
s.append(tabla([
    ["Aspecto", "PPO (aprendizaje por refuerzo)", "Control tradicional (PID, MPC, ZMP)"],
    ["Modelo necesario", "Un simulador fiel, no un modelo analítico", "Un modelo matemático explícito"],
    ["Diseño", "Se diseña la recompensa y se entrena", "Se diseñan y ajustan las ganancias a mano"],
    ["Tiempo de cómputo en el robot", "Muy bajo: una red pequeña (64×64) se evalúa en microsegundos",
     "Bajo en PID; alto en MPC, que optimiza en cada paso"],
    ["Tiempo de diseño", "Entrenamiento largo (horas, millones de pasos)",
     "Rápido en PID; largo en MPC por el modelado"],
    ["Robustez ante lo no modelado", "Alta, si se entrenó con esas variaciones",
     "Limitada a lo que el modelo previó"],
    ["Adaptación a otro robot", "Cambiar medidas y reentrenar", "Rediseñar el modelo y las ganancias"],
    ["Precisión de seguimiento", "Moderada: busca cumplir la recompensa, no un error cero",
     "Alta y predecible"],
    ["Garantías de estabilidad", "No hay prueba formal (caja negra)",
     "Hay pruebas formales (Lyapunov, márgenes)"],
    ["Interpretabilidad", "Baja: difícil explicar por qué hace algo",
     "Alta: cada ganancia tiene un significado"],
    ["Riesgos", "Brecha sim-to-real y comportamientos inesperados",
     "Falla si la realidad se aleja del modelo"],
], [4.2 * cm, 6.4 * cm, 6.4 * cm]))

s += [P("¿Cuándo conviene cada uno?", h2),
      B("<b>Control tradicional:</b> cuando se necesita precisión, certificación o una explicación de "
        "cada acción. Por ejemplo, brazos industriales, posicionamiento fino o sistemas bien modelados "
        "y lineales."),
      B("<b>PPO:</b> cuando el sistema es difícil de modelar (contactos, servos con retardo y zona "
        "muerta), cuando hay incertidumbre o cuando se quiere adaptar el método a otros robots. La "
        "locomoción con patas es justamente ese caso."),
      B("<b>Lo mejor de ambos, que es lo que hace esta tesis:</b> el enfoque residual. La marcha "
        "nominal y el supervisor clásico aportan estructura, límites y seguridad, y PPO aporta "
        "adaptación y robustez. Por eso el sistema es viable en un robot real de bajo costo. Si la red "
        "falla, la corrección acotada a ±0,08 rad y el supervisor impiden que el robot haga algo "
        "peligroso."),
      P("Frase para la sustentación", h2),
      P("«PPO no reemplaza al control clásico: lo complementa. La marcha nominal garantiza la forma y "
        "la seguridad, y la política aprende a corregir lo que el modelo no captura, como el retardo de "
        "los servos. Como solo necesita un simulador fiel, el mismo método se puede llevar a otro "
        "cuadrúpedo, o incluso a un hexápodo, cambiando las dimensiones y reentrenando.»", quote)]


def pie(c, d):
    c.saveState(); c.setFont("DV", 8); c.setFillColor(colors.grey)
    c.drawRightString(letter[0] - 2 * cm, 1.2 * cm, f"Página {d.page}")
    c.drawString(2 * cm, 1.2 * cm, "Nova Spot Micro · Conclusiones y PPO frente al control tradicional")
    c.restoreState()


doc = SimpleDocTemplate(sys.argv[1], pagesize=letter, leftMargin=2 * cm, rightMargin=2 * cm,
                        topMargin=1.8 * cm, bottomMargin=1.8 * cm,
                        title="Conclusiones y alcance del control PPO", author="Nova Spot Micro")
doc.build(s, onFirstPage=pie, onLaterPages=pie)
