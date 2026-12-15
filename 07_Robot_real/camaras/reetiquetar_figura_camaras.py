#!/usr/bin/env python3
"""Reetiqueta la figura de identificación de patas por cámaras (21-oct-2026).

Borra las etiquetas automáticas («P1 tibia», «? pie», ...) de la figura de la tesis y pone el
nombre real de cada articulación o pieza: Coxa N, Fémur N, Tibia N y Pie N, con N = número de pata
(1 delantera derecha, 2 delantera izquierda, 3 trasera derecha, 4 trasera izquierda). La pata de
cada pieza es la que dio la identificación por movimiento (colores_patas.json); se quitaron las
manchas sin pata («?») y las que caían sobre otra pieza (por ejemplo «P1 pie» sobre la cinta roja
del fémur).

Uso: python3 reetiquetar_figura_camaras.py ENTRADA.jpg SALIDA.png
"""
import sys

import cv2
import numpy as np
from PIL import Image, ImageDraw, ImageFont

ESC = 1.6                                    # las coordenadas se tomaron en paneles ampliados 1,6×
PANEL = [(0, 30), (644, 30), (0, 398), (644, 398)]   # esquina sup. izq. de cada panel
TITULOS = ["Frontal", "Lado derecho", "Lado izquierdo", "Desde abajo"]

# Etiquetas viejas: (panel, x_punto, y_punto, x_fin_texto) en coordenadas ampliadas.
VIEJAS = {
    0: [(368, 217, 530), (395, 292, 555), (690, 226, 850), (590, 347, 735), (713, 358, 795),
        (385, 435, 495), (660, 425, 795), (637, 512, 752), (905, 18, 1000), (712, 10, 725)],
    1: [(350, 78, 400), (410, 80, 505), (535, 60, 640), (595, 40, 690), (735, 62, 892),
        (703, 103, 892), (268, 138, 432), (330, 215, 442), (678, 307, 812), (678, 388, 812),
        (318, 447, 452), (678, 522, 790)],
    2: [(560, 20, 652), (357, 190, 472), (845, 150, 1030), (880, 155, 1030), (838, 225, 942),
        (875, 252, 1030), (350, 352, 482), (877, 363, 1012), (280, 480, 397), (848, 465, 982),
        (828, 510, 942)],
    3: [(318, 52, 492), (400, 30, 495), (680, 45, 792), (620, 68, 732), (285, 390, 417), (250, 420, 367),
        (637, 408, 690), (712, 405, 832), (812, 435, 927)],
}

# Etiquetas nuevas: (panel, texto, x_obj, y_obj, x_caja, y_caja) en coordenadas ampliadas.
# El objetivo es la pieza; la caja es donde va el texto (unida por una línea).
NUEVAS = [
    (0, "Coxa 2", 420, 150, 60, 60), (0, "Coxa 1", 655, 160, 830, 60),
    (0, "Fémur 2", 365, 225, 60, 190), (0, "Fémur 1", 695, 235, 830, 190),
    (0, "Tibia 2", 372, 440, 60, 330), (0, "Tibia 1", 665, 440, 830, 330),
    (0, "Tibia 3 (atrás)", 592, 352, 440, 300), (0, "Pie 1", 640, 510, 830, 450),
    (1, "Fémur 1", 268, 150, 30, 120), (1, "Tibia 1", 318, 430, 30, 400),
    (1, "Fémur 3", 720, 90, 840, 150), (1, "Tibia 3", 682, 350, 840, 330),
    (1, "Pie 3", 680, 515, 840, 470),
    (2, "Fémur 4", 400, 110, 40, 80), (2, "Tibia 4", 352, 350, 40, 300),
    (2, "Pie 4", 285, 478, 40, 440), (2, "Fémur 2", 880, 200, 610, 150),
    (2, "Tibia 2", 877, 370, 610, 330), (2, "Pie 2", 835, 505, 610, 460),
    (3, "Tibia 1", 340, 60, 60, 40), (3, "Pie 3", 655, 60, 800, 40),
    (3, "Tibia 2", 292, 395, 60, 330), (3, "Pie 2", 215, 450, 60, 450),
    (3, "Tibia 4", 712, 405, 820, 330), (3, "Pie 4", 850, 450, 820, 470),
]

# Color por pata, igual que en el esquema de numeración del 15-sep.
COLOR = {1: (230, 120, 20), 2: (30, 140, 60), 3: (40, 80, 200), 4: (200, 40, 60)}
FUENTE = "/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf"
FUENTE_N = "/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf"


def a_orig(p, x, y):
    return int(PANEL[p][0] + x / ESC), int(PANEL[p][1] + y / ESC)


def borrar_viejas(img):
    """Enmascara los puntos y el texto de cada etiqueta vieja y rellena con inpainting."""
    mascara = np.zeros(img.shape[:2], np.uint8)
    mediana = cv2.medianBlur(img, 7)
    dif = np.abs(img.astype(int) - mediana.astype(int)).max(axis=2)
    for p, filas in VIEJAS.items():
        for x, y, xf in filas:
            cx, cy = a_orig(p, x, y)
            cv2.circle(mascara, (cx, cy), 9, 255, -1)
            x1, _ = a_orig(p, xf, y)
            x0, y0, y1 = cx + 4, cy - 13, cy + 12
            caja = np.zeros_like(mascara)
            caja[max(y0, 0):y1, cx:x1 + 2] = 1
            # trazos del texto: píxeles que se separan de su entorno, o muy claros
            claro = img.max(axis=2) > 175
            trazo = ((dif > 28) | claro) & (caja > 0)
            mascara[trazo] = 255
            mascara[max(y0, 0):y1, x0:x1 + 2][dif[max(y0, 0):y1, x0:x1 + 2] > 18] = 255
    mascara = cv2.dilate(mascara, np.ones((3, 3), np.uint8))
    # nunca tocar las franjas de título
    mascara[:30] = 0
    mascara[365:398] = 0
    return cv2.inpaint(img, mascara, 4, cv2.INPAINT_TELEA)


def dibujar(img_bgr):
    im = Image.fromarray(cv2.cvtColor(img_bgr, cv2.COLOR_BGR2RGB))
    d = ImageDraw.Draw(im)
    f = ImageFont.truetype(FUENTE, 17)
    for p, texto, xo, yo, xc, yc in NUEVAS:
        n = int(texto.split()[1])
        col = COLOR[n]
        ox, oy = a_orig(p, xo, yo)
        bx, by = a_orig(p, xc, yc)
        l, t, r, b = d.textbbox((0, 0), texto, font=f)
        w, h = r - l + 14, b - t + 10
        cx = min(max(bx, bx), PANEL[p][0] + 640 - w - 2)
        cy = by
        # línea del punto al borde más cercano de la caja
        ex = cx if ox < cx else cx + w
        ey = cy + h // 2
        d.line([(ox, oy), (ex, ey)], fill=(255, 255, 255), width=5)
        d.line([(ox, oy), (ex, ey)], fill=col, width=3)
        d.ellipse([ox - 7, oy - 7, ox + 7, oy + 7], fill=col, outline=(255, 255, 255), width=2)
        d.rounded_rectangle([cx, cy, cx + w, cy + h], radius=6, fill=(255, 255, 255),
                            outline=col, width=3)
        d.text((cx + 7 - l, cy + 5 - t), texto, font=f, fill=(25, 25, 25))
    return im


def leyenda(im):
    """Añade abajo una franja con el significado de los números y de los colores de cinta."""
    W, H = im.size
    alto = 74
    out = Image.new("RGB", (W, H + alto), (255, 255, 255))
    out.paste(im, (0, 0))
    d = ImageDraw.Draw(out)
    fb, fn = ImageFont.truetype(FUENTE, 17), ImageFont.truetype(FUENTE_N, 16)
    nombres = {1: "Pata 1 · delantera derecha", 2: "Pata 2 · delantera izquierda",
               3: "Pata 3 · trasera derecha", 4: "Pata 4 · trasera izquierda"}
    x = 16
    for n in (1, 2, 3, 4):
        y = H + 12
        d.rounded_rectangle([x, y, x + 22, y + 20], radius=4, fill=COLOR[n])
        d.text((x + 30, y), nombres[n], font=fb, fill=(25, 25, 25))
        x += 318
    d.text((16, H + 44), "El número de cada etiqueta es la pata.  Cintas: fémur rojo · tibia verde · "
           "pie amarillo.  Coxa = cadera (gira la pata hacia el lado; no lleva cinta).",
           font=fn, fill=(70, 70, 70))
    return out


def main():
    ent, sal = sys.argv[1], sys.argv[2]
    img = cv2.imread(ent)
    limpia = borrar_viejas(img)
    final = leyenda(dibujar(limpia))
    final.save(sal)
    if len(sys.argv) > 3:
        cv2.imwrite(sys.argv[3], limpia)
    print("guardada", sal, final.size)


if __name__ == "__main__":
    main()
