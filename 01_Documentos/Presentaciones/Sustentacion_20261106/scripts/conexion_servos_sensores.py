"""Dos planos eléctricos descritos por el usuario el 17-nov-2026 (mismo estilo que conexion_encoders.py):
  1) PCA9685: VCC lógico y GND al Arduino, OE a GND, SDA/SCL a A4/A5; servos con VCC y GND directo de la fuente
     y señal desde los canales 0-3 (coxas 1-4), 4-7 (fémures 1-4) y 8-11 (tibias 1-4); todas las tierras unidas.
  2) Multiplexor analógico CD74HC4067: S0-S3 a D6-D9, VCC y GND al Arduino; canales en el mismo orden que el PCA,
     cada uno desde un amplificador operacional en modo seguidor (12 en total) alimentado con 5 V y GND del Arduino.
     SIG a A0 y EN a GND como en diagrama_electrico.py (el usuario no los mencionó).
Uso: python3 conexion_servos_sensores.py carpeta_salida"""
import os
import sys

from matplotlib.patches import Polygon

from conexion_encoders import Lienzo, NAVY, AZUL, TINTA, GRIS, GRIS_C, TINTE, ROJO, NEGRO, SDA_C, SCL_C

PWM_C = "#E65100"      # señal de servo
SEL_C = "#A31A9A"      # líneas de selección del multiplexor
ANA_C = "#2E7D32"      # señal analógica
TINTE_M = "#F6EAF5"
ART = [f"{a} {i}" for a in ("Coxa", "Fémur", "Tibia") for i in (1, 2, 3, 4)]


def bloque(L, x0, y0, x1, y1, titulo, sub=None, fill=TINTE, borde=AZUL):
    L.caja(x0, y0, x1, y1, fill=fill, borde=borde, lw=1.3)
    L.txt((x0 + x1) / 2, y1 + 0.35, titulo, 10.5, borde, b=True)
    if sub:
        L.txt((x0 + x1) / 2, y0 - 0.32, sub, 7, GRIS, i=True)


def pin(L, x, y, nombre, lado, c=TINTA, sz=7.2):
    """Nombre del pin dentro del bloque y una patita hacia fuera."""
    if lado == "der":
        L.linea([(x, y), (x + 0.15, y)], GRIS, 0.9)
        L.txt(x - 0.12, y, nombre, sz, c, ha="right", b=True)
    else:
        L.linea([(x - 0.15, y), (x, y)], GRIS, 0.9)
        L.txt(x + 0.12, y, nombre, sz, c, ha="left", b=True)


def tierra(L, x, y):
    L.linea([(x, y), (x, y - 0.22)], NEGRO, 1.1)
    for k, w in enumerate((0.22, 0.14, 0.06)):
        L.linea([(x - w, y - 0.22 - 0.07 * k), (x + w, y - 0.22 - 0.07 * k)], NEGRO, 1.1)


def llave(L, x, y0, y1, texto, sub, c=NAVY):
    """Corchete vertical con el nombre del grupo."""
    L.linea([(x, y0), (x + 0.15, y0), (x + 0.15, y1), (x, y1)], c, 1.0)
    L.txt(x + 0.35, (y0 + y1) / 2 + 0.2, texto, 8.5, c, ha="left", b=True)
    L.txt(x + 0.35, (y0 + y1) / 2 - 0.22, sub, 7, GRIS, ha="left", i=True)


def leyenda(L, y, items, x0):
    x = x0
    for s, c in items:
        L.linea([(x, y), (x + 0.6, y)], c, 2.2)
        L.txt(x + 0.75, y, s, 7.2, TINTA, ha="left")
        x += 0.75 + 0.16 * len(s) + 0.9


# ---------------------------------------------------------------- 1) PCA9685 y servos
def figura_pca(ruta):
    W, H = 30.0, 21.0
    L = Lienzo(W, H)
    L.txt(W / 2, H - 0.6, "Conexión del controlador de servos PCA9685", 14, NAVY, b=True)
    L.txt(W / 2, H - 1.15, "Lógica e I²C desde el Arduino; los 12 servos se alimentan directamente de la fuente y "
                           "reciben solo la señal PWM del PCA9685", 8, GRIS, i=True)

    # Arduino
    ax0, ax1, ay0, ay1 = 1.0, 5.6, 7.6, 14.0
    bloque(L, ax0, ay0, ax1, ay1, "Arduino Uno")
    ys = {"5V": 13.0, "GND": 12.2, "A4": 10.4, "A5": 9.6}
    for k, c in (("5V", ROJO), ("GND", NEGRO), ("A4", SDA_C), ("A5", SCL_C)):
        pin(L, ax1, ys[k], {"A4": "A4 (SDA)", "A5": "A5 (SCL)"}.get(k, k), "der", c)
    L.linea([(3.3, ay0), (3.3, ay0 - 0.15)], GRIS, 0.9)
    L.txt(3.3, ay0 + 0.3, "GND", 7.2, NEGRO, b=True)

    # PCA9685
    px0, px1, py0, py1 = 9.5, 14.6, 2.9, 16.6
    bloque(L, px0, py0, px1, py1, "PCA9685", "controlador PWM de 16 canales (I²C)")
    for k, c in (("VCC", ROJO), ("GND", NEGRO), ("OE", NEGRO), ("SDA", SDA_C), ("SCL", SCL_C)):
        pin(L, px0, {"VCC": 13.0, "GND": 12.2, "OE": 11.4, "SDA": 10.4, "SCL": 9.6}[k], k, "izq", c)
    ych = [15.9 - 0.8 * i for i in range(16)]
    for i, y in enumerate(ych):
        pin(L, px1, y, f"PWM {i}", "der", PWM_C if i < 12 else GRIS_C, 6.8)
        if i >= 12:
            L.txt(px1 + 0.3, y, "libre", 6.3, GRIS_C, ha="left", i=True)

    # cables Arduino -> PCA
    xa = ax1 + 0.15
    L.linea([(xa, 13.0), (px0 - 0.15, 13.0)], ROJO, 1.4)
    L.linea([(xa, 12.2), (px0 - 0.15, 12.2)], NEGRO, 1.4)
    L.linea([(8.4, 11.4), (px0 - 0.15, 11.4)], NEGRO, 1.4)
    L.linea([(8.4, 11.4), (8.4, 12.2)], NEGRO, 1.4)
    L.punto(8.4, 12.2, NEGRO)
    L.txt(8.25, 11.15, "OE a GND", 6.5, GRIS, ha="right", i=True)
    L.linea([(xa, 10.4), (px0 - 0.15, 10.4)], SDA_C, 1.4)
    L.linea([(xa, 9.6), (px0 - 0.15, 9.6)], SCL_C, 1.4)
    L.txt((xa + px0) / 2 - 0.4, 13.25, "5 V lógica", 6.8, ROJO, i=True)

    # fuente y buses
    xr, xn = 25.1, 25.7
    L.caja(23.6, 17.4, 28.6, 19.0, fill="#FFF3E0", borde=PWM_C, lw=1.3)
    L.txt(26.1, 18.45, "Fuente de los servos", 9, PWM_C, b=True)
    L.txt(xr, 17.75, "+", 10, ROJO, b=True)
    L.txt(xn, 17.75, "−", 10, NEGRO, b=True)
    yfin = ych[11]
    L.linea([(xr, 17.4), (xr, yfin)], ROJO, 1.6)
    L.linea([(xn, 17.4), (xn, yfin - 0.12)], NEGRO, 1.6)

    # servos
    sx0, sx1 = 19.2, 23.6
    for i in range(12):
        y = ych[i]
        L.linea([(px1 + 0.15, y), (sx0, y)], PWM_C, 1.4)
        L.caja(sx0, y - 0.3, sx1, y + 0.3, fill="white", borde=GRIS, lw=0.9, r=0.1)
        L.txt(sx0 + 0.2, y, f"Servo {ART[i]}", 7.5, TINTA, ha="left", b=True)
        L.txt(sx1 - 0.15, y + 0.12, "V+", 5.6, ROJO, ha="right", b=True)
        L.txt(sx1 - 0.15, y - 0.13, "GND", 5.6, NEGRO, ha="right", b=True)
        L.linea([(sx1, y + 0.12), (xr, y + 0.12)], ROJO, 1.0)
        L.punto(xr, y + 0.12, ROJO, 2.6)
        L.linea([(sx1, y - 0.13), (xn, y - 0.13)], NEGRO, 1.0)
        L.punto(xn, y - 0.13, NEGRO, 2.6)
    for g, (nombre, sub) in enumerate((("Coxas", "PWM 0 – 3"), ("Fémures", "PWM 4 – 7"), ("Tibias", "PWM 8 – 11"))):
        llave(L, 26.2, ych[4 * g + 3] - 0.25, ych[4 * g] + 0.25, nombre, sub)

    # tierra común
    L.linea([(xn, yfin - 0.12), (xn, 1.6), (3.3, 1.6), (3.3, ay0 - 0.15)], NEGRO, 1.6)
    L.punto(xn, yfin - 0.12, NEGRO)
    L.txt(14.4, 1.85, "Tierra común: GND de la fuente unido al GND del Arduino (todas las tierras unidas)", 7.5,
          NEGRO, b=True)

    leyenda(L, 0.65, [("VCC / V+", ROJO), ("GND", NEGRO), ("SDA", SDA_C), ("SCL", SCL_C), ("Señal PWM", PWM_C)], 6.2)
    L.guardar(ruta)


# ---------------------------------------------------------------- 2) multiplexor y seguidores
def seguidor(L, xa, y, etiqueta):
    """Operacional en modo seguidor apuntando a la izquierda: salida en xa, entradas a la derecha."""
    xb, hh = xa + 1.8, 0.33
    L.ax.add_patch(Polygon([(xa, y), (xb, y + hh), (xb, y - hh)], closed=True, fc="white", ec=NAVY, lw=1.1, zorder=5))
    L.txt(xb - 0.18, y + 0.15, "+", 7, ANA_C, b=True, z=7)
    L.txt(xb - 0.18, y - 0.15, "−", 7, TINTA, b=True, z=7)
    # entrada + desde la señal
    L.linea([(xb, y + 0.15), (xb + 1.0, y + 0.15)], ANA_C, 1.1)
    L.ax.add_patch(Polygon([(xb + 0.62, y + 0.15 + 0.1), (xb + 0.62, y + 0.15 - 0.1), (xb + 0.48, y + 0.15)],
                           closed=True, fc=ANA_C, ec=ANA_C, zorder=5))
    L.ax.add_patch(__import__("matplotlib.patches", fromlist=["Circle"]).Circle(
        (xb + 1.06, y + 0.15), 0.06, fc="white", ec=ANA_C, lw=1.0, zorder=6))
    L.txt(xb + 1.25, y + 0.15, f"Señal {etiqueta}", 7.5, TINTA, ha="left", b=True)
    # realimentación: salida a la entrada −
    xf = xa - 0.35
    L.linea([(xb, y - 0.15), (xb + 0.3, y - 0.15), (xb + 0.3, y - 0.5), (xf, y - 0.5), (xf, y)], NAVY, 1.0)
    L.punto(xf, y, NAVY, 2.8)
    # alimentación
    xm = xa + 1.05
    ht = hh * (xm - xa) / 1.8
    L.linea([(xm, y + ht), (xm, y + 0.42)], ROJO, 1.0)
    L.txt(xm, y + 0.52, "5 V", 5.6, ROJO, b=True)
    L.linea([(xm, y - ht), (xm, y - 0.36)], NEGRO, 1.0)
    L.txt(xm - 0.08, y - 0.31, "GND", 5.4, NEGRO, ha="right", b=True)


def figura_mux(ruta):
    W, H = 30.0, 23.6
    L = Lienzo(W, H)
    L.txt(W / 2, H - 0.6, "Conexión del multiplexor analógico CD74HC4067 y los 12 seguidores", 14, NAVY, b=True)
    L.txt(W / 2, H - 1.15, "Cada señal pasa por un amplificador operacional en modo seguidor de voltaje antes de "
                           "entrar al multiplexor; el Arduino elige el canal con S0 – S3", 8, GRIS, i=True)

    # Arduino
    ax0, ax1, ay0, ay1 = 1.0, 5.6, 11.0, 20.0
    bloque(L, ax0, ay0, ax1, ay1, "Arduino Uno")
    pa = {"5V": 19.0, "GND": 18.2, "D6": 16.0, "D7": 15.2, "D8": 14.4, "D9": 13.6, "A0": 12.0}
    colores = {"5V": ROJO, "GND": NEGRO, "A0": ANA_C}
    for k, y in pa.items():
        pin(L, ax1, y, k, "der", colores.get(k, SEL_C))

    # multiplexor
    mx0, mx1 = 9.5, 14.5
    ych = [19.6 - 1.15 * i for i in range(12)] + [6.2, 5.7, 5.2, 4.7]
    my0, my1 = 4.2, 20.2
    bloque(L, mx0, my0, mx1, my1, "CD74HC4067", "multiplexor analógico de 16 canales", fill=TINTE_M, borde=SEL_C)
    pm = {"VCC": 19.0, "GND": 18.2, "S0": 16.0, "S1": 15.2, "S2": 14.4, "S3": 13.6, "SIG": 12.0, "EN": 10.4}
    for k, y in pm.items():
        c = {"VCC": ROJO, "GND": NEGRO, "SIG": ANA_C, "EN": NEGRO}.get(k, SEL_C)
        pin(L, mx0, y, k, "izq", c)
    for i, y in enumerate(ych):
        pin(L, mx1, y, f"C{i}", "der", ANA_C if i < 12 else GRIS_C, 6.8)
        if i >= 12:
            L.txt(mx1 + 0.3, y, "libre", 6.3, GRIS_C, ha="left", i=True)

    xa = ax1 + 0.15
    for (ka, km), c in zip((("5V", "VCC"), ("GND", "GND"), ("D6", "S0"), ("D7", "S1"), ("D8", "S2"), ("D9", "S3"),
                            ("A0", "SIG")), (ROJO, NEGRO, SEL_C, SEL_C, SEL_C, SEL_C, ANA_C)):
        L.linea([(xa, pa[ka]), (mx0 - 0.15, pm[km])], c, 1.4)
    L.txt((xa + mx0) / 2, 16.35, "selección de canal", 6.8, SEL_C, i=True)
    L.txt((xa + mx0) / 2, 12.3, "salida analógica", 6.8, ANA_C, i=True)
    tierra(L, mx0 - 0.15 - 0.6, pm["EN"])
    L.linea([(mx0 - 0.75, pm["EN"]), (mx0 - 0.15, pm["EN"])], NEGRO, 1.2)
    L.txt(mx0 - 0.95, pm["EN"] + 0.05, "EN a GND", 6.5, GRIS, ha="right", i=True)

    # seguidores
    xo = 17.4
    for i in range(12):
        y = ych[i]
        L.linea([(mx1 + 0.15, y), (xo, y)], ANA_C, 1.3)
        seguidor(L, xo, y, ART[i])
    for g, (nombre, sub) in enumerate((("Coxas", "C0 – C3"), ("Fémures", "C4 – C7"), ("Tibias", "C8 – C11"))):
        llave(L, 23.7, ych[4 * g + 3] - 0.4, ych[4 * g] + 0.35, nombre, sub)

    # nota de alimentación
    L.caja(16.8, 2.6, 28.6, 5.4, fill="white", borde=GRIS_C, lw=0.8)
    L.txt(17.1, 5.0, "Amplificadores operacionales (12, uno por señal)", 8, NAVY, b=True, ha="left")
    L.txt(17.1, 4.35, "• Modo seguidor: salida unida a la entrada (−); la señal entra por (+).", 7.2, TINTA, ha="left")
    L.txt(17.1, 3.75, "• Alimentación: V+ al 5 V del Arduino y V− al GND del Arduino.", 7.2, TINTA, ha="left")
    L.txt(17.1, 3.15, "• Salida de cada seguidor → canal del multiplexor en el mismo orden que el PCA9685.", 7.2,
          TINTA, ha="left")

    leyenda(L, 0.9, [("5 V", ROJO), ("GND", NEGRO), ("Selección S0–S3", SEL_C), ("Señal analógica", ANA_C),
                     ("Realimentación", NAVY)], 5.4)
    L.guardar(ruta)


if __name__ == "__main__":
    out = sys.argv[1] if len(sys.argv) > 1 else "."
    os.makedirs(out, exist_ok=True)
    figura_pca(os.path.join(out, "conexion_pca9685_servos.png"))
    figura_mux(os.path.join(out, "conexion_multiplexor_seguidores.png"))
    print("listo:", out)
