#!/usr/bin/env python3
"""Diagrama de flujo pequeño: cómo intervienen las cámaras en el ciclo de mejora sim-to-real.

Colores de las diapositivas del 8-dic: verde = robot real, azul = simulación, rojo = PPO,
morado = visión (cámaras y análisis de video).
Uso: python3 diagrama_flujo_camaras.py SALIDA.png
"""
import sys

from PIL import Image, ImageDraw, ImageFont

K = 2                                         # se dibuja a doble tamaño para que se vea nítido
W, H = 1500, 700
VERDE, VERDE_F = (30, 123, 60), (231, 244, 234)
AZUL, AZUL_F = (0, 32, 96), (232, 238, 248)
ROJO, ROJO_F = (181, 34, 43), (251, 234, 234)
MORADO, MORADO_F = (106, 50, 140), (243, 236, 248)
GRIS, TXT = (95, 95, 95), (30, 30, 30)
FB = "/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf"
FN = "/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf"

im = Image.new("RGB", (W * K, H * K), (255, 255, 255))
d = ImageDraw.Draw(im)


def f(tam, negrita=False):
    return ImageFont.truetype(FB if negrita else FN, tam * K)


def caja(x, y, w, h, n, titulo, lineas, col, fondo):
    d.rounded_rectangle([x * K, y * K, (x + w) * K, (y + h) * K], radius=14 * K, fill=fondo,
                        outline=col, width=3 * K)
    # número en círculo
    d.ellipse([(x + 12) * K, (y + 12) * K, (x + 42) * K, (y + 42) * K], fill=col)
    d.text(((x + 27) * K, (y + 27) * K), str(n), font=f(17, True), fill=(255, 255, 255), anchor="mm")
    d.text(((x + 52) * K, (y + 27) * K), titulo, font=f(19, True), fill=col, anchor="lm")
    for i, l in enumerate(lineas):
        txt = "   " + l.strip() if l.startswith(" ") else "· " + l
        d.text(((x + 18) * K, (y + 62 + i * 27) * K), txt, font=f(16), fill=TXT)


def flecha(puntos, col=GRIS, punteada=False, ancho=4):
    pts = [(px * K, py * K) for px, py in puntos]
    if punteada:
        for (x0, y0), (x1, y1) in zip(pts, pts[1:]):
            largo = max(abs(x1 - x0), abs(y1 - y0))
            paso = 14 * K
            for s in range(0, int(largo), paso * 2):
                a, b = s / largo, min(s + paso, largo) / largo
                d.line([(x0 + (x1 - x0) * a, y0 + (y1 - y0) * a),
                        (x0 + (x1 - x0) * b, y0 + (y1 - y0) * b)], fill=col, width=ancho * K)
    else:
        d.line(pts, fill=col, width=ancho * K, joint="curve")
    (x0, y0), (x1, y1) = pts[-2], pts[-1]
    L = 16 * K
    if x1 != x0:
        s = 1 if x1 > x0 else -1
        tri = [(x1, y1), (x1 - s * L, y1 - L * 0.6), (x1 - s * L, y1 + L * 0.6)]
    else:
        s = 1 if y1 > y0 else -1
        tri = [(x1, y1), (x1 - L * 0.6, y1 - s * L), (x1 + L * 0.6, y1 - s * L)]
    d.polygon(tri, fill=col)


# título
d.text((W // 2 * K, 34 * K), "Las cámaras en el ciclo de mejora sim-to-real", font=f(26, True),
       fill=AZUL, anchor="mm")

bw, bh, y1, y2 = 315, 168, 80, 400
xs = [40, 410, 780, 1150]
caja(xs[0], y1, bw, bh, 1, "Caminata en el robot", ["el actor PPO mueve los servos",
     "los encoders miden el ángulo"], VERDE, VERDE_F)
caja(xs[1], y1, bw, bh, 2, "5 cámaras graban", ["frente, lados, atrás y abajo",
     "con la misma hora que", " los sensores"], MORADO, MORADO_F)
caja(xs[2], y1, bw, bh, 3, "Análisis del video", ["qué pata es cada pieza",
     " (color + movimiento)", "ángulo y apoyo del pie"], MORADO, MORADO_F)
caja(xs[3], y1, bw, bh, 4, "Comparar", ["orden vs. cámara vs. encoder",
     "retardo 99 ms", "ganancia 1,08"], MORADO, MORADO_F)
caja(xs[3], y2, bw, bh, 5, "Ajustar el simulador", ["modelo del servo en MuJoCo:",
     "retardo, zona muerta", "y ganancia"], AZUL, AZUL_F)
caja(xs[2], y2, bw, bh, 6, "Reentrenar PPO", ["actor y crítico", "solo en simulación"],
     ROJO, ROJO_F)
caja(xs[0] + 150, y2 - 10, 440, 130, 7, "Evidencia", ["videos y gráficas para la tesis",
     "vibración, choques, pata que no sigue"], GRIS, (246, 246, 246))

cy1, cy2 = y1 + bh // 2, y2 + bh // 2
for a, b in zip(xs, xs[1:]):
    flecha([(a + bw + 4, cy1), (b - 6, cy1)])
flecha([(xs[3] + bw // 2, y1 + bh + 4), (xs[3] + bw // 2, y2 - 6)], AZUL)
flecha([(xs[3] - 4, cy2), (xs[2] + bw + 6, cy2)], ROJO)
# regreso: nueva política al robot
flecha([(xs[2] + bw // 2, y2 + bh + 4), (xs[2] + bw // 2, 610), (xs[0] + 50, 610),
        (xs[0] + 50, y1 + bh + 6)], VERDE, punteada=True)
d.text(((xs[0] + 60 + xs[2] + bw // 2) // 2 * K, 630 * K), "nueva política (solo el actor) al robot",
       font=f(16, True), fill=VERDE, anchor="mm")
# salida lateral a evidencia
flecha([(xs[2] + 60, y1 + bh + 4), (xs[2] + 60, 320), (xs[0] + 370, 320),
        (xs[0] + 370, y2 - 16)], GRIS, ancho=3)

d.text((W // 2 * K, (H - 18) * K), "Las cámaras no entrenan: miden el robot desde fuera para que "
       "el simulador se parezca más a él.", font=f(16), fill=GRIS, anchor="mm")

im.save(sys.argv[1], dpi=(200, 200))
print("guardado", sys.argv[1], im.size)
