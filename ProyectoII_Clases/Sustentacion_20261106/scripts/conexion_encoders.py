"""Versión limpia de las dos hojas a mano del 17-nov-2026 sobre los encoders AS5600 de la plataforma:
  1) esquema de conexión: dos TCA9548A (M1, M2), rieles +/-, bus I2C hacia A4/A5, el conector tipo de 7 pines y,
     por pata, los pines de cada articulación y su canal del multiplexor;
  2) tabla resumen de colores: por articulación, color de VCC/GND/SCx/SDx en el conector y SCx/SDx en el multiplexor.
Los datos se copiaron tal cual de las hojas; los pines 57, 59, 61 y 62 no tienen color anotado.
Uso: python3 conexion_encoders.py carpeta_salida"""
import os
import sys

import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt  # noqa: E402
from matplotlib.patches import FancyBboxPatch, Circle, Rectangle  # noqa: E402

plt.rcParams["font.family"] = "DejaVu Sans"
NAVY, AZUL, TINTA, GRIS, GRIS_C = "#002060", "#2E3192", "#262626", "#595959", "#B0B0B0"
TINTE, TINTE_M = "#ECEEF8", "#F6EAF5"
ROJO, NEGRO, SDA_C, SCL_C = "#C62828", "#262626", "#1565C0", "#00897B"

# ---------------------------------------------------------------- datos (copiados de las hojas)
FUNC = {}
_m1 = ["VCC", "NO", "GND", "NO", "SC0", "SD0", "NO", "VCC", "NO", "GND", "NO", "SC1", "SD1", "NO",
       "VCC", "NO", "GND", "NO", "SC2", "SD2", "NO", "VCC", "NO", "GND", "NO", "SC3", "SD3", "NO",
       "VCC", "NO", "GND", "NO", "SC4", "SD4", "NO", "VCC", "NO", "GND", "NO", "SC5", "SD5", "NO"]
_m2 = ["VCC", "NO", "GND", "NO", "SC0", "SD0", "NO", "VCC", "NO", "GND", "NO", "SC1", "SD1", "NO",
       "VCC", "NO", "GND", "NO", "SC3", "SD3", "NO", "VCC", "NO", "GND", "NO", "SC4", "SD4", "NO",
       "VCC", "NO", "GND", "NO", "SC6", "SD6", "NO", "VCC", "NO", "GND", "NO", "SC5", "SD5", "NO"]
for i, f in enumerate(_m1 + _m2):
    FUNC[i + 1] = f

COLOR = dict(enumerate([
    "Morado", "NO", "Gris", "NO", "Verde", "Azul", "NO", "Morado", "NO", "Gris", "NO", "Verde", "Azul", "NO",
    "Rojo", "NO", "Café", "NO", "Amarillo", "Naranja", "NO", "Rojo", "NO", "Café", "NO", "Blanco", "Negro", "NO",
    "Azul", "NO", "Verde", "NO", "Amarillo", "Naranja", "NO", "Blanco", "NO", "Negro", "NO", "Morado", "Gris", "NO",
    "Blanco", "NO", "Negro", "NO", "Café", "Rojo", "NO", "Blanco", "NO", "Negro", "NO", "Morado", "Gris", "NO",
    "", "NO", "", "NO", "", "", "NO", "Blanco", "NO", "Negro", "NO", "Morado", "Gris", "NO",
    "Morado", "NO", "Gris", "NO", "Azul", "Verde", "NO", "Rojo", "NO", "Café", "NO", "Amarillo", "Verde", "NO"], 1))

MUX_COLOR = {
    "M1": [("SD0", "Rojo"), ("SC0", "Café"), ("SD1", "Gris"), ("SC1", "Morado"), ("SD2", "Naranja"),
           ("SC2", "Amarillo"), ("SD3", "Amarillo"), ("SC3", "Naranja"), ("SD4", "Naranja"), ("SC4", "Amarillo"),
           ("SD5", "Gris"), ("SC5", "Morado")],
    "M2": [("SD0", "Amarillo"), ("SC0", "Naranja"), ("SD1", "Negro"), ("SC1", "Blanco"), ("SD2", ""),
           ("SC2", ""), ("SD3", "Naranja"), ("SC3", "Amarillo"), ("SD4", "Verde"), ("SC4", "Azul"),
           ("SD5", "Amarillo"), ("SC5", "Verde")],
}
ORDEN = ["Tibia 4", "Fémur 4", "Coxa 4", "Tibia 3", "Fémur 3", "Coxa 3",
         "Tibia 1", "Fémur 1", "Coxa 1", "Tibia 2", "Fémur 2", "Coxa 2"]

# conector -> primer pin (7 pines consecutivos)
CONECTOR = {}
for p, base in zip((1, 2, 3, 4), (1, 22, 43, 64)):
    for k, art in enumerate(("Tibia", "Fémur", "Coxa")):
        CONECTOR[(p, art)] = base + 7 * k

HEX = {"Morado": "#7B3FA0", "Gris": "#8E8E8E", "Verde": "#2E9E4A", "Azul": "#2F6FD0", "Rojo": "#D32F2F",
       "Café": "#8B5A2B", "Amarillo": "#F4C430", "Naranja": "#F08A24", "Blanco": "#FFFFFF", "Negro": "#1E1E1E"}


def color_func(f):
    if f == "VCC":
        return ROJO
    if f == "GND":
        return NEGRO
    if f.startswith("SC"):
        return SCL_C
    if f.startswith("SD"):
        return SDA_C
    return GRIS_C


# ---------------------------------------------------------------- utilidades de dibujo
class Lienzo:
    def __init__(self, w, h, y0=0.0):
        self.fig = plt.figure(figsize=(w / 2.54, (h - y0) / 2.54), dpi=300)
        self.ax = self.fig.add_axes([0, 0, 1, 1])
        self.ax.set_xlim(0, w)
        self.ax.set_ylim(y0, h)
        self.ax.axis("off")
        self.fig.patch.set_facecolor("white")

    def caja(self, x0, y0, x1, y1, fill=TINTE, borde=AZUL, lw=1.2, r=0.15, z=2):
        self.ax.add_patch(FancyBboxPatch((x0, y0), x1 - x0, y1 - y0,
                                         boxstyle=f"round,pad=0,rounding_size={r}",
                                         fc=fill, ec=borde, lw=lw, zorder=z))

    def txt(self, x, y, s, sz=8, c=TINTA, ha="center", va="center", b=False, i=False, z=6, **kw):
        self.ax.text(x, y, s, fontsize=sz, color=c, ha=ha, va=va, fontweight="bold" if b else "normal",
                     fontstyle="italic" if i else "normal", zorder=z, **kw)

    def linea(self, pts, c, lw=1.1, z=3, ls="-"):
        xs, ys = zip(*pts)
        self.ax.plot(xs, ys, color=c, lw=lw, ls=ls, solid_capstyle="round", solid_joinstyle="round", zorder=z)

    def punto(self, x, y, c, ms=3.4):
        self.ax.plot([x], [y], "o", ms=ms, color=c, zorder=7)

    def flecha(self, x0, y0, x1, y1, c=TINTA, lw=1.1):
        self.ax.annotate("", xy=(x1, y1), xytext=(x0, y0), zorder=6,
                         arrowprops=dict(arrowstyle="-|>", color=c, lw=lw, mutation_scale=9))

    def guardar(self, ruta):
        self.fig.savefig(ruta, dpi=300, facecolor="white")
        plt.close(self.fig)


# ---------------------------------------------------------------- figura 1: esquema
def canal(base):
    """(multiplexor, canal) del conector que empieza en el pin base."""
    return ("M1" if base <= 42 else "M2"), int(FUNC[base + 4][2:])


def conector_tipo(L, x, y):
    """Conector de 7 pines, igual en las 12 articulaciones (3 pines a la izquierda y 4 a la derecha)."""
    w, h = 4.1, 2.05
    L.caja(x, y, x + w, y + h, fill="white", borde=GRIS, lw=0.9, r=0.18)
    L.txt(x + w / 2, y + h + 0.5, "Conector de cada articulación", 7, NAVY, b=True)
    L.txt(x + w / 2, y + h + 0.17, "(los 12 tienen el mismo orden)", 6.3, GRIS, i=True)
    fun = ["VCC", "NO", "GND", "NO", "SCx", "SDx", "NO"]
    pos = [(x + 0.4, y + h - 0.42 - 0.5 * k) for k in range(3)] + \
          [(x + w - 0.4, y + h - 0.3 - 0.49 * k) for k in range(4)]
    for k, ((px, py), f) in enumerate(zip(pos, fun)):
        c = color_func(f)
        L.ax.add_patch(Circle((px, py), 0.19, fc="white" if f == "NO" else c, ec=c, lw=0.9, zorder=5))
        L.txt(px, py, str(k + 1), 6, GRIS if f == "NO" else "white", b=True, z=8)
        if k < 3:
            L.txt(px + 0.32, py, f, 6.8, c, ha="left", b=f != "NO")
        else:
            L.txt(px - 0.32, py, f, 6.8, c, ha="right", b=f != "NO")


def pata(L, x, y_top, num, orden, w=5.6):
    """Tarjeta de una pata: articulación, pines del conector y canal del multiplexor."""
    h = 0.75 + 0.62 * 3 + 0.15
    L.caja(x, y_top - h, x + w, y_top, fill="white", borde=GRIS_C, lw=0.9, r=0.15)
    L.caja(x, y_top - 0.62, x + w, y_top, fill=NAVY, borde=NAVY, lw=0.8, r=0.15)
    L.ax.add_patch(Rectangle((x, y_top - 0.62), w, 0.3, fc=NAVY, ec="none", zorder=2))
    L.txt(x + 0.25, y_top - 0.31, f"Pata {num}", 9, "white", ha="left", b=True)
    L.txt(x + w - 0.25, y_top - 0.31, "pines  →  canal", 6.5, "#C9D2EC", ha="right", i=True)
    for k, art in enumerate(orden):
        base = CONECTOR[(num, art)]
        m, ch = canal(base)
        yy = y_top - 1.0 - 0.62 * k
        L.txt(x + 0.25, yy, art, 8, TINTA, ha="left", b=True)
        L.txt(x + 2.15, yy, f"{base} – {base + 6}", 8, GRIS, ha="left")
        L.caja(x + w - 1.65, yy - 0.22, x + w - 0.2, yy + 0.22, fill=TINTE, borde=AZUL, lw=0.7, r=0.08)
        L.txt(x + w - 0.925, yy, f"{m} · {ch}", 7.5, AZUL, b=True)


def mux(L, x0, y0, nombre, conexiones):
    """TCA9548A: pines a la izquierda y canales a la derecha, en el orden de la hoja."""
    w, h = 4.0, 5.3
    L.caja(x0, y0, x0 + w, y0 + h, fill=TINTE, borde=AZUL, lw=1.3)
    izq = ["VCC", "GND", "SDA", "SCL", "RST", "A0", "A1", "A2", "SD0", "SC0", "SD1", "SC1"]
    der = ["SC7", "SD7", "SC6", "SD6", "SC5", "SD5", "SC4", "SD4", "SC3", "SD3", "SC2", "SD2"]
    dy = (h - 0.5) / 12
    ys = [y0 + h - 0.45 - dy * k for k in range(12)]
    for s, yy in zip(izq, ys):
        L.txt(x0 + 0.15, yy, s, 6.3, TINTA, ha="left")
        L.linea([(x0 - 0.12, yy), (x0, yy)], GRIS, 0.8)
    for s, yy in zip(der, ys):
        L.txt(x0 + w - 0.15, yy, s, 6.3, TINTA, ha="right")
        L.linea([(x0 + w, yy), (x0 + w + 0.12, yy)], GRIS, 0.8)
    L.txt(x0 + w / 2, y0 + h / 2 + 0.25, nombre, 17, AZUL, b=True)
    L.txt(x0 + w / 2, y0 + h / 2 - 0.35, "TCA9548A", 7, GRIS, b=True)
    return dict(zip(izq, ys))


def figura_esquema(ruta):
    W, H = 30.0, 26.0
    L = Lienzo(W, H, 5.5)
    L.txt(W / 2, H - 0.6, "Esquema de conexión de los encoders AS5600 a la plataforma", 14, NAVY, b=True)
    L.txt(W / 2, H - 1.15, "Dos multiplexores I²C TCA9548A (M1 y M2) y 12 conectores de 7 pines, "
                           "uno por articulación", 8, GRIS, i=True)

    # placa
    bx0, by0, bx1, by1 = 8.6, 7.3, 21.4, 21.6
    L.caja(bx0, by0, bx1, by1, fill="#FAFAFC", borde=NAVY, lw=1.6, r=0.3)
    L.caja(bx0 + 0.25, by0 + 0.25, bx1 - 0.25, by1 - 0.25, fill="none", borde=GRIS_C, lw=0.7, r=0.25)

    # pinout AS5600
    L.caja(13.1, 22.3, 16.9, 24.2, fill="white", borde=GRIS, lw=0.9)
    L.txt(15.0, 23.95, "Encoder AS5600", 7, NAVY, b=True)
    for k, s in enumerate(("VCC", "OUT", "GND")):
        L.txt(13.35, 23.5 - 0.42 * k, s, 6.5, color_func(s) if s != "OUT" else GRIS, ha="left", b=True)
    for k, s in enumerate(("DIR", "SCL", "SDA", "GPO")):
        c = {"SCL": SCL_C, "SDA": SDA_C}.get(s, GRIS)
        L.txt(16.65, 23.55 - 0.35 * k, s, 6.5, c, ha="right", b=True)

    # borneras
    def bornera(x, y):
        L.caja(x, y, x + 0.55, y + 1.05, fill="#DDE3F0", borde=AZUL, lw=0.9, r=0.06)
        for yy in (y + 0.78, y + 0.27):
            L.ax.add_patch(Circle((x + 0.275, yy), 0.15, fc="white", ec=AZUL, lw=0.8, zorder=5))
            L.linea([(x + 0.17, yy - 0.1), (x + 0.38, yy + 0.1)], AZUL, 0.7, z=6)
        return (y + 0.78, y + 0.27)

    yb1 = bornera(10.6, 19.6)
    yb2 = bornera(11.6, 19.6)
    for yy, s, c in zip(yb1, ("SDx", "SCx"), (SDA_C, SCL_C)):
        L.flecha(10.6, yy, 7.2, yy, c)
        L.txt(7.1, yy, s, 8, c, ha="right", b=True)
    for yy, s, c in zip(yb2, ("A4  (SDA)", "A5  (SCL)"), (SDA_C, SCL_C)):
        L.linea([(12.15, yy), (12.7, yy)], c)
        L.caja(12.7, yy - 0.2, 13.3, yy + 0.2, fill="white", borde=GRIS, lw=0.7, r=0.04)
        L.flecha(13.3, yy, 14.1, yy, c)
        L.txt(14.2, yy, s, 8, c, ha="left", b=True)
    L.txt(16.3, 19.55, "hacia el Arduino", 6.5, GRIS, i=True, ha="left")
    L.txt(19.6, 20.15, "↑", 18, NAVY)

    # rieles de alimentación y multiplexores
    xp, xn, xsda, xscl, xm = 9.35, 9.85, 10.6, 11.05, 12.3
    L.txt(xp, 18.95, "+", 11, ROJO, b=True)
    L.txt(xn, 18.95, "−", 11, NEGRO, b=True)
    m1 = mux(L, xm, 13.15, "M1", None)
    m2 = mux(L, xm, 7.65, "M2", None)
    for y0, y1 in ((13.2, 18.6), (7.7, 12.95)):
        for x, c in ((xp, ROJO), (xn, NEGRO)):
            L.ax.add_patch(Rectangle((x - 0.13, y0), 0.26, y1 - y0, fc="white", ec=c, lw=1.0, zorder=3))
            L.linea([(x, y0 + 0.1), (x, y1 - 0.1)], c, 0.6, z=3, ls=(0, (2, 2)))

    def a_riel(y, x, c):
        L.linea([(x, y), (xm - 0.12, y)], c, 1.0, z=4)
        L.punto(x, y, c)

    # M1: VCC y RST a +, GND y A0-A2 a −   (dirección 0x70)
    a_riel(m1["VCC"], xp, ROJO)
    a_riel(m1["RST"], xp, ROJO)
    for s in ("GND", "A0", "A1", "A2"):
        a_riel(m1[s], xn, NEGRO)
    # M2: VCC, RST y A0 a +, GND, A1 y A2 a −   (dirección 0x71)
    for s in ("VCC", "RST", "A0"):
        a_riel(m2[s], xp, ROJO)
    for s in ("GND", "A1", "A2"):
        a_riel(m2[s], xn, NEGRO)

    # bus I2C: SDA y SCL de M1 y M2 hasta las borneras
    ytop = 19.85
    for x, s, c in ((xsda, "SDA", SDA_C), (xscl, "SCL", SCL_C)):
        L.linea([(x, m2[s]), (x, ytop)], c, 1.3, z=5)
        for m in (m1, m2):
            L.linea([(x, m[s]), (xm - 0.12, m[s])], c, 1.3, z=5)
            L.punto(x, m[s], c)
    L.linea([(xsda, ytop), (xsda, 20.6), (11.875, 20.6), (11.875, yb2[0])], SDA_C, 1.3, z=5)
    L.linea([(xscl, yb1[1] - 0.45), (xscl, ytop)], SCL_C, 1.3, z=5)
    L.linea([(xscl, yb1[1] - 0.45), (11.45, yb1[1] - 0.45), (11.45, yb2[1]), (11.6, yb2[1])], SCL_C, 1.3, z=5)
    L.linea([(xsda, 20.6), (10.875, 20.6), (10.875, yb1[0] + 0.0)], SDA_C, 1.3, z=5)
    L.linea([(xscl, yb1[1] - 0.45), (10.875, yb1[1] - 0.45), (10.875, yb1[1] - 0.15)], SCL_C, 1.3, z=5)

    # notas dentro de la placa
    L.caja(17.2, 14.6, 20.9, 17.6, fill="white", borde=GRIS_C, lw=0.7)
    L.txt(19.05, 17.25, "Direcciones I²C", 7, NAVY, b=True)
    L.txt(17.4, 16.7, "M1: A0 A1 A2 → −", 6.5, TINTA, ha="left")
    L.txt(17.4, 16.3, "      0x70", 6.5, GRIS, ha="left", b=True)
    L.txt(17.4, 15.75, "M2: A0 → +, A1 A2 → −", 6.5, TINTA, ha="left")
    L.txt(17.4, 15.35, "      0x71", 6.5, GRIS, ha="left", b=True)
    L.txt(17.4, 14.85, "RST de ambos a +", 6.3, GRIS, ha="left", i=True)

    conector_tipo(L, 16.85, 8.6)

    # tarjetas de las patas
    pata(L, 1.0, 18.4, 1, ("Tibia", "Fémur", "Coxa"))
    pata(L, 1.0, 11.6, 4, ("Tibia", "Fémur", "Coxa"))
    pata(L, 23.4, 18.4, 2, ("Tibia", "Fémur", "Coxa"))
    pata(L, 23.4, 11.6, 3, ("Tibia", "Fémur", "Coxa"))
    for x in (3.8, 26.2):
        L.txt(x, 14.2, "M1 · 0  =  multiplexor M1, canal 0\n(pines SC0 y SD0 del conector)", 6.3, GRIS, i=True)

    # frente
    L.txt(W / 2, 6.75, "▼  Frente del robot  ▼", 8.5, NAVY, b=True)

    # leyenda
    ly = 6.0
    items = [("VCC", ROJO), ("GND", NEGRO), ("SCx / SCL (reloj)", SCL_C), ("SDx / SDA (datos)", SDA_C),
             ("NO = sin conexión", GRIS_C)]
    x = 5.2
    for s, c in items:
        L.ax.add_patch(Circle((x, ly), 0.13, fc=c, ec=c, zorder=5))
        L.txt(x + 0.25, ly, s, 7, TINTA, ha="left")
        x += 4.2
    L.guardar(ruta)


# ---------------------------------------------------------------- figura 2: colores
def muestra(L, x, y, nombre, w=0.55, h=0.26):
    if not nombre:
        L.ax.add_patch(Rectangle((x, y - h / 2), w, h, fc="white", ec=GRIS_C, lw=0.7, ls=(0, (2, 1.5)), zorder=5))
        return
    L.ax.add_patch(Rectangle((x, y - h / 2), w, h, fc=HEX[nombre], ec="#555555", lw=0.6, zorder=5))


def figura_colores(ruta):
    """Una sola tabla: cada fila es una articulación con sus colores en el conector y en el multiplexor."""
    W = 30.0
    filas = [(p, art) for p in (1, 2, 3, 4) for art in ("Tibia", "Fémur", "Coxa")]
    rh, top_h = 0.78, 3.2
    H = top_h + 0.35 + rh * 12 + 1.1
    L = Lienzo(W, H)
    L.txt(W / 2, H - 0.6, "Colores de cable de los encoders AS5600", 14, NAVY, b=True)
    L.txt(W / 2, H - 1.15, "Cada fila es una articulación: color de cada señal en su conector de la placa "
                           "y en el canal del multiplexor", 8, GRIS, i=True)
    numero = {nombre: k + 1 for k, nombre in enumerate(ORDEN)}
    mux_col = {m: dict(v) for m, v in MUX_COLOR.items()}

    # columnas: (título, x inicial, ancho)
    cols = [("Pata", 2.0), ("Articulación", 2.7), ("Encoder", 1.9), ("Pines", 2.2), ("Canal", 2.0),
            ("VCC", 2.65), ("GND", 2.65), ("SCx", 2.65), ("SDx", 2.65), ("SCx", 2.65), ("SDx", 2.65)]
    x0 = (W - sum(w for _, w in cols)) / 2
    xs = []
    x = x0
    for _, w in cols:
        xs.append(x)
        x += w
    x_fin = x
    y_hdr = H - top_h + 0.4
    # grupos de encabezado
    for (t, i0, i1, c) in (("Conector de la placa (pin 1, 3, 5, 6)", 5, 8, NAVY), ("Multiplexor", 9, 10, AZUL)):
        L.caja(xs[i0] + 0.05, y_hdr + 0.55, xs[i1] + cols[i1][1] - 0.05, y_hdr + 1.1, fill=c, borde=c, lw=0.8, r=0.08)
        L.txt((xs[i0] + xs[i1] + cols[i1][1]) / 2, y_hdr + 0.82, t, 8, "white", b=True)
    for k, ((t, w), xx) in enumerate(zip(cols, xs)):
        c = color_func(t) if k >= 5 else NAVY
        L.txt(xx + 0.15, y_hdr, t, 8, c, ha="left", b=True)
    L.linea([(x0, y_hdr - 0.35), (x_fin, y_hdr - 0.35)], NAVY, 1.2)

    y = y_hdr - 0.35
    for i, (p, art) in enumerate(filas):
        yy = y - rh * (i + 0.5)
        if p % 2 == 1:
            L.ax.add_patch(Rectangle((x0, yy - rh / 2), x_fin - x0, rh, fc="#F2F4FA", ec="none", zorder=1))
        if art == "Tibia":
            L.txt(xs[0] + 0.15, y - rh * (i + 1.5), f"Pata {p}", 9.5, NAVY, ha="left", b=True)
            if p > 1:
                L.linea([(x0, yy + rh / 2), (x_fin, yy + rh / 2)], GRIS_C, 0.8)
        base = CONECTOR[(p, art)]
        m, ch = canal(base)
        L.txt(xs[1] + 0.15, yy, art, 8.5, TINTA, ha="left", b=True)
        L.txt(xs[2] + 0.15, yy, f"n.º {numero[f'{art} {p}']}", 8, GRIS, ha="left")
        L.txt(xs[3] + 0.15, yy, f"{base} – {base + 6}", 8, GRIS, ha="left")
        L.caja(xs[4] + 0.1, yy - 0.22, xs[4] + 1.6, yy + 0.22, fill=TINTE, borde=AZUL, lw=0.7, r=0.08)
        L.txt(xs[4] + 0.85, yy, f"{m} · {ch}", 7.5, AZUL, b=True)
        celdas = [(base, COLOR[base]), (base + 2, COLOR[base + 2]), (base + 4, COLOR[base + 4]),
                  (base + 5, COLOR[base + 5]), (None, mux_col[m].get(f"SC{ch}", "")),
                  (None, mux_col[m].get(f"SD{ch}", ""))]
        for k, (pin, col) in enumerate(celdas):
            xx = xs[5 + k] + 0.15
            muestra(L, xx, yy, col, 0.5, 0.3)
            L.txt(xx + 0.62, yy, col if col else "sin anotar", 8 if col else 7, TINTA if col else GRIS,
                  ha="left", i=not col)
    yb = y - rh * 12
    L.linea([(x0, yb), (x_fin, yb)], NAVY, 1.2)

    # leyenda inferior
    ly = yb - 0.65
    L.txt(W / 2, ly, "Pines 2, 4 y 7 de cada conector: sin conexión.    Encoder n.º = orden de lectura.    "
                     "Sin anotar = no quedó registrado en la hoja.", 7, GRIS, i=True)
    L.guardar(ruta)


if __name__ == "__main__":
    out = sys.argv[1] if len(sys.argv) > 1 else "."
    os.makedirs(out, exist_ok=True)
    figura_esquema(os.path.join(out, "esquema_conexion_encoders.png"))
    figura_colores(os.path.join(out, "colores_cables_encoders.png"))
    print("listo:", out)
