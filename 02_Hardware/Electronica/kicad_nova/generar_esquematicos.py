#!/usr/bin/env python3
"""Genera el proyecto KiCad 8 con los esquemáticos eléctricos del Nova Spot Micro (17-nov-2026).

Hojas:
  1. nova.kicad_sch       Control y actuadores: Arduino Uno, PCA9685, 12 servos MG996R, alimentación.
  2. encoders.kicad_sch   Encoders: 2 multiplexores I2C TCA9548A y 12 módulos AS5600.
  3. potenciometros.kicad_sch  Potenciómetros: CD74HC4067, 12 seguidores de tensión (3 x LM324), 12 potenciómetros.

Fuente del cableado: firmware ~/CODIGO/movimiento_suspendido_11_servos (5-nov-2026), Tabla de canales del
capítulo 11 de la tesis, sensores_robot.json y el mapa de encoders del operador.
Uso:  python3 generar_esquematicos.py  &&  ./exportar.sh
"""
import copy
import re
import uuid
from pathlib import Path

AQUI = Path(__file__).resolve().parent
LIBDIR = Path("/usr/share/kicad/symbols")
PROYECTO = "nova"
G = 2.54
FECHA = "2026-11-17"

# ----------------------------------------------------------------------------- s-expresiones
_TOK = re.compile(r'\(|\)|"(?:\\.|[^"\\])*"|[^\s()]+')


def parse(texto):
    pila = [[]]
    for t in _TOK.findall(texto):
        if t == "(":
            pila.append([])
        elif t == ")":
            x = pila.pop()
            pila[-1].append(x)
        else:
            pila[-1].append(t)
    return pila[0][0]


def dump(x):
    if isinstance(x, list):
        return "(" + " ".join(dump(e) for e in x) + ")"
    return x


def q(s):
    return '"' + str(s).replace("\\", "\\\\").replace('"', '\\"').replace("\n", "\\n") + '"'


def U():
    return str(uuid.uuid4())


def f(v):
    v = round(v, 4)
    return str(int(v)) if v == int(v) else f"{v:g}"


# ----------------------------------------------------------------------------- símbolos
_libs = {}


def cargar_lib(lib):
    if lib not in _libs:
        _libs[lib] = parse((LIBDIR / f"{lib}.kicad_sym").read_text())
    return _libs[lib]


def simbolo_oficial(lib_id):
    lib, nombre = lib_id.split(":")
    raiz = cargar_lib(lib)
    tabla = {e[1].strip('"'): e for e in raiz if isinstance(e, list) and e and e[0] == "symbol"}
    s = copy.deepcopy(tabla[nombre])
    ext = [e for e in s if isinstance(e, list) and e[0] == "extends"]
    if ext:  # símbolo derivado: se aplana con el cuerpo del padre
        padre = copy.deepcopy(tabla[ext[0][1].strip('"')])
        pnombre = padre[1].strip('"')
        props = [e for e in s if isinstance(e, list) and e[0] == "property"]
        nuevo = [e for e in padre if not (isinstance(e, list) and e[0] == "property")]
        for e in nuevo:
            if isinstance(e, list) and e[0] == "symbol":
                e[1] = q(e[1].strip('"').replace(pnombre, nombre, 1))
        nuevo[2:2] = props
        s = nuevo
    s[1] = q(lib_id)
    return s


def pines(simb):
    """{número: (x, y, ángulo, unidad, nombre, tipo)} en coordenadas de biblioteca."""
    out = {}
    for e in simb:
        if isinstance(e, list) and e[0] == "symbol":
            unidad = int(e[1].strip('"').rsplit("_", 2)[1])
            for p in e:
                if isinstance(p, list) and p[0] == "pin":
                    at = next(z for z in p if isinstance(z, list) and z[0] == "at")
                    nom = next(z for z in p if isinstance(z, list) and z[0] == "name")[1].strip('"')
                    num = next(z for z in p if isinstance(z, list) and z[0] == "number")[1].strip('"')
                    out[(num, unidad)] = (float(at[1]), float(at[2]), int(float(at[3])), unidad, nom, p[1])
    return out


def modulo(nombre, izq, der, arriba=(), abajo=(), ancho=None, descripcion=""):
    """Símbolo de un módulo (placa de conexión) con sus pines de cabecera.
    Cada pin: (nombre, número, tipo). None deja un hueco."""
    filas = max(len(izq), len(der), 1)
    alto = (filas + 1) * G
    largo = max([len(p[0]) for p in list(izq) + list(der) if p] + [3])
    ancho = ancho or max(10.16, round((largo * 2 * 1.27 + 6) / G) * G)
    a2 = ancho / 2
    y0 = (filas - 1) * G / 2
    y0 = round(y0 / G) * G if filas % 2 == 1 else y0
    top = y0 + (3 * G if arriba else G)
    bot = y0 - filas * G - (2 * G if abajo else 0)
    pins = []

    def pin(tipo, x, y, ang, n, num):
        pins.append(["pin", tipo, "line", ["at", f(x), f(y), str(ang)], ["length", "2.54"],
                     ["name", q(n), ["effects", ["font", ["size", "1.27", "1.27"]]]],
                     ["number", q(num), ["effects", ["font", ["size", "1.27", "1.27"]]]]])

    for i, p in enumerate(izq):
        if p:
            pin(p[2], -a2 - G, y0 - i * G, 0, p[0], p[1])
    for i, p in enumerate(der):
        if p:
            pin(p[2], a2 + G, y0 - i * G, 180, p[0], p[1])
    for i, p in enumerate(arriba):
        pin(p[2], a2 - G * (len(arriba) - i), top + G, 270, p[0], p[1])
    for i, p in enumerate(abajo):
        pin(p[2], a2 - G * (len(abajo) - i), bot - G, 90, p[0], p[1])

    def prop(k, v, y, oculto=False, x=0.0, just=None):
        e = ["effects", ["font", ["size", "1.27", "1.27"]]]
        if just:
            e.append(["justify"] + just)
        if oculto:
            e.append(["hide", "yes"])
        return ["property", q(k), q(v), ["at", f(x), f(y), "0"], e]

    return ["symbol", q("Nova:" + nombre), ["pin_names", ["offset", "1.016"]], ["exclude_from_sim", "no"],
            ["in_bom", "yes"], ["on_board", "yes"],
            prop("Reference", "U", top + 1.27, x=-a2, just=["left", "bottom"]),
            prop("Value", nombre, bot - 1.27, x=-a2, just=["left", "top"]),
            prop("Footprint", "", 0, True), prop("Datasheet", "", 0, True), prop("Description", descripcion, 0, True),
            ["symbol", q(nombre + "_0_1"),
             ["rectangle", ["start", f(-a2), f(top)], ["end", f(a2), f(bot)],
              ["stroke", ["width", "0.254"], ["type", "default"]], ["fill", ["type", "background"]]]],
            ["symbol", q(nombre + "_1_1")] + pins]


P, PI, PW, BI, IN, OU = "passive", "power_in", "power_out", "bidirectional", "input", "output"
MODULOS = {
    "Modulo_PCA9685": modulo(
        "Modulo_PCA9685",
        izq=[("SCL", "3", IN), ("SDA", "4", BI), None, ("~{OE}", "2", IN)],
        der=[(f"PWM{i}", f"P{i}", OU) for i in range(16)],
        arriba=[("VCC", "5", PI), ("V+", "6", P)], abajo=[("GND", "1", PI)], ancho=22.86,
        descripcion="Módulo controlador PWM de 16 canales PCA9685, dirección 0x40"),
    "Modulo_TCA9548A": modulo(
        "Modulo_TCA9548A",
        izq=[("SCL", "3", IN), ("SDA", "4", BI), None, ("A0", "6", IN), ("A1", "7", IN), ("A2", "8", IN), None, ("~{RST}", "5", IN)],
        der=sum([[(f"SD{i}", f"D{i}", BI), (f"SC{i}", f"C{i}", BI)] for i in range(8)], []),
        arriba=[("VIN", "1", PI)], abajo=[("GND", "2", PI)], ancho=22.86,
        descripcion="Módulo multiplexor I2C de 8 canales TCA9548A"),
    "Modulo_AS5600": modulo(
        "Modulo_AS5600",
        izq=[("SCL", "5", IN), ("SDA", "6", BI)],
        der=[("DIR", "2", IN), ("OUT", "4", OU), ("GPO", "7", P)],
        arriba=[("VCC", "1", PI)], abajo=[("GND", "3", PI)], ancho=17.78,
        descripcion="Módulo encoder magnético AS5600 (I2C 0x36)"),
    "Modulo_CD74HC4067": modulo(
        "Modulo_CD74HC4067",
        izq=[("SIG", "1", BI), None, ("S0", "2", IN), ("S1", "3", IN), ("S2", "4", IN), ("S3", "5", IN), None, ("~{EN}", "6", IN)],
        der=[(f"C{i}", f"C{i}", BI) for i in range(16)],
        arriba=[("VCC", "7", PI)], abajo=[("GND", "8", PI)], ancho=17.78,
        descripcion="Módulo multiplexor analógico de 16 canales CD74HC4067"),
}


def definicion(lib_id):
    if lib_id.startswith("Nova:"):
        return copy.deepcopy(MODULOS[lib_id.split(":")[1]])
    return simbolo_oficial(lib_id)


# ----------------------------------------------------------------------------- hoja
def rot(x, y, r):
    """Coordenadas de biblioteca (y hacia arriba) -> desplazamiento en la hoja (y hacia abajo), rotación r."""
    vx, vy = x, -y
    if r == 0:
        return vx, vy
    if r == 90:
        return vy, -vx
    if r == 180:
        return -vx, -vy
    if r == 270:
        return -vy, vx


DIRS = {0: (1, 0), 90: (0, -1), 180: (-1, 0), 270: (0, 1)}  # en la hoja


class Comp:
    def __init__(self, hoja, lib_id, ref, valor, x, y, r=0, unidad=1, ocultar_valor=False, ocultar_ref=False,
                 pos_ref=None, pos_valor=None):
        self.pos_ref, self.pos_valor = pos_ref, pos_valor
        self.h, self.lib_id, self.ref, self.x, self.y, self.r, self.u = hoja, lib_id, ref, x, y, r, unidad
        hoja.usar(lib_id)
        self.p = pines(hoja.libs[lib_id])
        self.valor = valor
        self.ocv, self.ocr = ocultar_valor, ocultar_ref

    def pin(self, num):
        clave = (str(num), self.u) if (str(num), self.u) in self.p else (str(num), 0)
        px, py, ang, *_ = self.p[clave]
        dx, dy = rot(px, py, self.r)
        # el pin "apunta" hacia el cuerpo con ángulo ang; hacia afuera es ang+180
        afuera = (ang + 180 + self.r) % 360
        return (round(self.x + dx, 3), round(self.y + dy, 3)), DIRS[afuera]

    def nums(self):
        return sorted({k[0] for k in self.p if k[1] in (0, self.u)}, key=lambda s: (len(s), s))

    def sexp(self, ruta):
        def prop(k, v, dx, dy, oculto=False, just=None):
            e = ["effects", ["font", ["size", "1.27", "1.27"]]]
            if just:
                e.append(["justify"] + just.split())
            if oculto:
                e.append(["hide", "yes"])
            return ["property", q(k), q(v), ["at", f(self.x + dx), f(self.y + dy), "0"], e]
        lib = self.h.libs[self.lib_id]
        props = {e[1].strip('"'): e for e in lib if isinstance(e, list) and e[0] == "property"}

        def pos(k, defecto):
            if k in props:
                at = props[k][3]
                dx, dy = rot(float(at[1]), float(at[2]), self.r)
                ef = next((e for e in props[k] if isinstance(e, list) and e[0] == "effects"), [])
                js = next((e[1:] for e in ef if isinstance(e, list) and e[0] == "justify"), None)
                return dx, dy, (" ".join(js) if js and self.r == 0 else None)
            return defecto + (None,)
        rx, ry, rj = pos("Reference", (0, -5))
        vx, vy, vj = pos("Value", (0, 5))
        if self.pos_ref:
            rx, ry, rj = self.pos_ref
        if self.pos_valor:
            vx, vy, vj = self.pos_valor
        cuerpo = ["symbol", ["lib_id", q(self.lib_id)], ["at", f(self.x), f(self.y), str(self.r)],
                  ["unit", str(self.u)], ["exclude_from_sim", "no"], ["in_bom", "yes"], ["on_board", "yes"],
                  ["dnp", "no"], ["uuid", q(U())],
                  prop("Reference", self.ref, rx, ry, self.ocr, rj), prop("Value", self.valor, vx, vy, self.ocv, vj),
                  prop("Footprint", "", 0, 0, True), prop("Datasheet", "", 0, 0, True)]
        for n in self.nums():
            cuerpo.append(["pin", q(n), ["uuid", q(U())]])
        cuerpo.append(["instances", ["project", q(PROYECTO),
                                     ["path", q(ruta), ["reference", q(self.ref)], ["unit", str(self.u)]]]])
        return cuerpo


class Hoja:
    def __init__(self, archivo, titulo, comentarios, pagina):
        self.archivo, self.titulo, self.coms, self.pagina = archivo, titulo, comentarios, pagina
        self.uuid = U()
        self.libs, self.comps, self.items = {}, [], []
        self.npwr = 0
        self.conectados = set()

    def usar(self, lib_id):
        if lib_id not in self.libs:
            self.libs[lib_id] = definicion(lib_id)

    def comp(self, *a, **k):
        c = Comp(self, *a, **k)
        self.comps.append(c)
        return c

    def wire(self, a, b):
        self.items.append(["wire", ["pts", ["xy", f(a[0]), f(a[1])], ["xy", f(b[0]), f(b[1])]],
                           ["stroke", ["width", "0"], ["type", "default"]], ["uuid", q(U())]])

    def junction(self, p):
        self.items.append(["junction", ["at", f(p[0]), f(p[1])], ["diameter", "0"], ["color", "0", "0", "0", "0"],
                           ["uuid", q(U())]])

    def label(self, nombre, p, d, glob=False):
        ang = {(1, 0): 0, (-1, 0): 180, (0, -1): 90, (0, 1): 270}[d]
        just = "right" if ang in (180, 270) else "left"
        if glob:
            self.items.append(["global_label", q(nombre), ["shape", "bidirectional"], ["at", f(p[0]), f(p[1]), str(ang)],
                               ["fields_autoplaced", "yes"],
                               ["effects", ["font", ["size", "1.27", "1.27"]], ["justify", just]], ["uuid", q(U())],
                               ["property", q("Intersheetrefs"), q("${INTERSHEET_REFS}"), ["at", f(p[0]), f(p[1]), "0"],
                                ["effects", ["font", ["size", "1.27", "1.27"]], ["hide", "yes"]]]])
        else:
            self.items.append(["label", q(nombre), ["at", f(p[0]), f(p[1]), str(ang)],
                               ["effects", ["font", ["size", "1.27", "1.27"]], ["justify", just, "bottom"]],
                               ["uuid", q(U())]])

    def nc(self, p):
        self.items.append(["no_connect", ["at", f(p[0]), f(p[1])], ["uuid", q(U())]])

    def texto(self, t, x, y, tam=1.27, negrita=False, just="left"):
        fuente = ["font", ["size", f(tam), f(tam)]] + ([["bold", "yes"]] if negrita else [])
        self.items.append(["text", q(t), ["exclude_from_sim", "no"], ["at", f(x), f(y), "0"],
                           ["effects", fuente, ["justify", just, "top"]], ["uuid", q(U())]])

    def caja(self, x1, y1, x2, y2):
        self.items.append(["rectangle", ["start", f(x1), f(y1)], ["end", f(x2), f(y2)],
                           ["stroke", ["width", "0.1524"], ["type", "dash"]], ["fill", ["type", "none"]],
                           ["uuid", q(U())]])

    def power(self, lib_id, p, r=0):
        self.npwr += 1
        nombre = lib_id.split(":")[1]
        c = self.comp(lib_id, f"#PWR0{self.pagina}{self.npwr:02d}", nombre, p[0], p[1], r=r, ocultar_ref=True)
        return c

    # --- conexiones de alto nivel
    def a_label(self, c, num, nombre, largo=2 * G, glob=False):
        p, d = c.pin(num)
        e = (p[0] + d[0] * largo, p[1] + d[1] * largo)
        self.wire(p, e)
        self.label(nombre, e, d, glob)
        return e

    def a_power(self, c, num, lib_id, largo=G):
        p, d = c.pin(num)
        e = (p[0] + d[0] * largo, p[1] + d[1] * largo)
        if largo:
            self.wire(p, e)
        r = 0
        if "GND" in lib_id and d == (0, -1):
            r = 180
        if "GND" not in lib_id and d == (0, 1):
            r = 180
        if d in ((1, 0), (-1, 0)):
            r = 270 if (d == (-1, 0)) == ("GND" in lib_id) else 90
        self.power(lib_id, e, r)
        return e

    def unir(self, c, nums, lib_id, largo=2 * G, extra=2 * G):
        """Une pines contiguos de un mismo lado a una red de alimentación con un solo símbolo."""
        fines = []
        for n in nums:
            p, d = c.pin(n)
            e = (p[0] + d[0] * largo, p[1] + d[1] * largo)
            self.wire(p, e)
            fines.append(e)
        for a, b in zip(fines, fines[1:]):
            self.wire(a, b)
        for e in fines[1:-1]:
            self.junction(e)
        e0 = fines[0]
        e1 = (e0[0] + d[0] * extra, e0[1] + d[1] * extra)
        self.wire(e0, e1)
        if len(fines) > 1:
            self.junction(e0)
        r = 270 if (d == (-1, 0)) == ("GND" in lib_id) else 90
        if d in ((0, 1), (0, -1)):
            r = 0 if (d == (0, -1)) != ("GND" in lib_id) else 180
        self.power(lib_id, e1, r)

    def a_nc(self, c, num):
        p, _ = c.pin(num)
        self.nc(p)

    def sexp(self, raiz_uuid, hijas=()):
        ruta = "/" + raiz_uuid + ("" if self.uuid == raiz_uuid else "/" + self.sheet_uuid)
        partes = [["kicad_sch", ["version", "20231120"], ["generator", q("eeschema")], ["generator_version", q("8.0")],
                   ["uuid", q(self.uuid)], ["paper", q("A4")],
                   ["title_block", ["title", q(self.titulo)], ["date", q(FECHA)], ["rev", q("1")],
                    ["company", q("Universidad Santo Tomás · Ingeniería Electrónica · Nova Spot Micro")]]
                   + [["comment", str(i + 1), q(c)] for i, c in enumerate(reversed(self.coms))],
                   ["lib_symbols"] + list(self.libs.values())]]
        cuerpo = partes[0]
        cuerpo += self.items
        cuerpo += [c.sexp(ruta) for c in self.comps]
        for h in hijas:
            cuerpo.append(h)
        if self.uuid == raiz_uuid:
            cuerpo.append(["sheet_instances", ["path", q("/"), ["page", q("1")]]])
        return cuerpo


# ----------------------------------------------------------------------------- mapas del cableado
PCA = {0: "COXA1", 1: "COXA2", 2: "COXA3", 3: "COXA4", 4: "FEMUR1", 5: "FEMUR2", 6: "FEMUR3", 7: "FEMUR4",
       12: "TIBIA1", 9: "TIBIA2", 10: "TIBIA3", 14: "TIBIA4"}
NOMBRE = {"COXA": "Coxa", "FEMUR": "Fémur", "TIBIA": "Tibia"}
PATA = {"1": "delantera der.", "2": "delantera izq.", "3": "trasera der.", "4": "trasera izq."}
TCA = {"0x70": {0: "TIBIA1", 1: "FEMUR1", 2: "COXA1", 3: "TIBIA2", 4: "FEMUR2", 5: "COXA2"},
       "0x71": {0: "TIBIA3", 1: "FEMUR3", 2: "COXA3", 4: "TIBIA4", 5: "FEMUR4", 6: "COXA4"}}
MUX = {0: "COXA1", 1: "COXA2", 2: "COXA4", 3: "COXA3", 4: "C4", 5: "FEMUR2", 6: "FEMUR4", 7: "C7",
       8: "FEMUR1", 9: "FEMUR3", 10: "TIBIA4", 11: "TIBIA3"}


def legible(art):
    if art.startswith("C") and art[1:].isdigit():
        return f"canal {art}"
    return f"{NOMBRE[art[:-1]]} {art[-1]} ({PATA[art[-1]]})"


# ----------------------------------------------------------------------------- hoja 1
def hoja_control():
    h = Hoja("nova.kicad_sch", "Control y actuadores",
             ["Hoja 1/3: Arduino Uno, controlador PWM PCA9685, 12 servos MG996R y alimentación",
              "Bus I2C a 400 kHz (A4/A5). PCA9685 en 0x40 (A0-A5 sin puentear), 50 Hz",
              "Fuente de servos: 6 V regulados; masa común con el Arduino en un solo punto",
              "Cableado según el firmware movimiento_suspendido_11_servos (5-nov-2026)"], 1)
    h.sheet_uuid = h.uuid
    # Arduino
    a = h.comp("MCU_Module:Arduino_UNO_R3", "A1", "Arduino Uno R3", 45.72, 101.6, pos_valor=(5.08, 34.29, "left"))
    h.a_power(a, "5", "power:+5V")
    pts = [a.pin(n)[0] for n in ("29", "6", "7")]
    fines = [(x, y + G) for x, y in pts]
    for p_, e_ in zip(pts, fines):
        h.wire(p_, e_)
    h.wire(fines[0], fines[1])
    h.wire(fines[1], fines[2])
    h.junction(fines[1])
    h.wire(fines[1], (fines[1][0], fines[1][1] + G))
    h.power("power:GND", (fines[1][0], fines[1][1] + G))
    for n, net in (("19", "MUX_S0"), ("20", "MUX_S1"), ("21", "MUX_S2"), ("22", "MUX_S3")):
        h.a_label(a, n, net, 2 * G, glob=True)
    h.a_label(a, "9", "MUX_SIG", 2 * G, glob=True)
    h.a_label(a, "13", "SDA", 2 * G, glob=True)
    h.a_label(a, "14", "SCL", 2 * G, glob=True)
    h.a_label(a, "31", "SDA", 2 * G, glob=True)
    h.a_label(a, "32", "SCL", 2 * G, glob=True)
    for n in ("4", "8", "2", "3", "30", "10", "11", "12", "15", "16", "17", "18", "23", "24", "25", "26", "27", "28"):
        h.a_nc(a, n)
    h.texto("USB (115 200 baudios) al PC de control:\nalimenta el Arduino y la lógica a 5 V", 27.94, 62.23)
    h.texto("D4-D7: selección de canal del CD74HC4067 (D4 = S0)\nA0: salida del multiplexor analógico", 15.24, 142.24)

    # Alimentación de servos
    j = h.comp("Connector_Generic:Conn_01x02", "J1", "Fuente 6 V", 38.1, 165.1, r=0)
    p1, _ = j.pin("1")
    p2, _ = j.pin("2")
    e1 = (p1[0] - 2 * G, p1[1])
    e2 = (p2[0] - 2 * G, p2[1])
    h.wire(p1, e1)
    h.wire(p2, e2)
    h.wire(e1, (e1[0], e1[1] - G))
    h.power("power:+6V", (e1[0], e1[1] - G))
    h.wire(e2, (e2[0], e2[1] + G))
    h.power("power:GND", (e2[0], e2[1] + G))
    h.power("power:PWR_FLAG", (e1[0] - 2 * G, e1[1]))
    h.wire((e1[0] - 2 * G, e1[1]), e1)
    h.junction(e1)
    h.power("power:PWR_FLAG", (e2[0] - 2 * G, e2[1]), r=180)
    h.wire((e2[0] - 2 * G, e2[1]), e2)
    h.junction(e2)
    h.texto("Fuente de laboratorio regulada para los servos.\n6 V; su negativo se une a GND del Arduino\nen un solo punto (masa común).", 15.24, 175.26)

    # PCA9685
    u = h.comp("Nova:Modulo_PCA9685", "U1", "PCA9685 (0x40)", 116.84, 101.6)
    h.a_power(u, "5", "power:+5V")
    h.a_nc(u, "6")
    h.a_power(u, "1", "power:GND")
    h.a_label(u, "3", "SCL", 2 * G, glob=True)
    h.a_label(u, "4", "SDA", 2 * G, glob=True)
    h.a_power(u, "2", "power:GND", largo=2 * G)
    for ch in range(16):
        if ch in PCA:
            h.a_label(u, f"P{ch}", "PWM_" + PCA[ch], 3 * G)
        else:
            h.a_nc(u, f"P{ch}")
    h.texto("~{OE} a GND: salidas siempre habilitadas.\nV+ del módulo sin usar: los servos\nse alimentan directo de la fuente.", 99.06, 149.86)

    # Servos: dos columnas con barras de +6V y GND
    for col, (x0, chs) in enumerate(((193.04, [0, 4, 12, 1, 5, 9]), (269.24, [2, 6, 10, 3, 7, 14]))):
        xr_v, xr_g = x0 - 12.7, x0 - 15.24
        ys = [33.02 + i * 22.86 for i in range(6)]
        for i, (y, ch) in enumerate(zip(ys, chs)):
            art = PCA[ch]
            m = h.comp("Motor:Motor_Servo", f"M{col * 6 + i + 1}", "MG996R", x0, y)
            pp, _ = m.pin("1")
            pv, _ = m.pin("2")
            pg, _ = m.pin("3")
            h.wire(pp, (xr_g - 2 * G, pp[1]))
            h.label("PWM_" + art, (xr_g - 2 * G, pp[1]), (-1, 0))
            h.wire(pv, (xr_v, pv[1]))
            if i < 5:
                h.junction((xr_v, pv[1]))
            h.wire(pg, (xr_g, pg[1]))
            if i > 0:
                h.junction((xr_g, pg[1]))
            h.texto(f"{NOMBRE[art[:-1]]} {art[-1]} · CH{ch}", x0 - 6.35, y + 7.62, 1.27)
        top = ys[0] - 2 * G - 2 * G
        bot = ys[-1] + 2 * G + 2 * G
        # barras partidas en cada derivación (KiCad solo une cables por sus extremos)
        pv = [top] + ys
        for y1, y2 in zip(pv, pv[1:]):
            h.wire((xr_v, y1), (xr_v, y2))
        h.power("power:+6V", (xr_v, top))
        pg = [y + G for y in ys] + [bot]
        for y1, y2 in zip(pg, pg[1:]):
            h.wire((xr_g, y1), (xr_g, y2))
        h.power("power:GND", (xr_g, bot))
    h.texto("Servomotores MG996R (6 V, 11 kgf·cm). Señal PWM de 50 Hz desde el PCA9685;\n"
            "alimentación directa desde la fuente de 6 V. CH8, CH11, CH13 y CH15 libres.\n"
            "Patas: 1 delantera derecha, 2 delantera izquierda, 3 trasera derecha, 4 trasera izquierda.", 66.04, 165.1)
    return h


# ----------------------------------------------------------------------------- hoja 2
def hoja_encoders():
    h = Hoja("encoders.kicad_sch", "Encoders magnéticos AS5600",
             ["Hoja 2/3: 12 encoders AS5600 detrás de dos multiplexores I2C TCA9548A",
              "TCA9548A U2 en 0x70 (A0=A1=A2=0) y U3 en 0x71 (A0=1); todos los AS5600 en 0x36",
              "Conector de cada articulación: 1 VCC, 3 GND, 5 SCx, 6 SDx; 2, 4 y 7 sin conexión",
              "Mapa de canales: firmware movimiento_suspendido_11_servos y mapa del operador"], 2)
    refs = iter(range(4, 16))
    celdas = iter([(106.68 + c * 48.26, 35.56 + r * 45.72) for r in range(3) for c in range(4)])
    for k, (dir_, y0) in enumerate((("0x70", 60.96), ("0x71", 142.24))):
        t = h.comp("Nova:Modulo_TCA9548A", f"U{2 + k}", f"TCA9548A ({dir_})", 45.72, y0)
        h.a_power(t, "1", "power:+5V")
        h.a_power(t, "2", "power:GND")
        h.a_label(t, "3", "SCL", 2 * G, glob=True)
        h.a_label(t, "4", "SDA", 2 * G, glob=True)
        h.a_power(t, "5", "power:+5V", largo=2 * G)
        if dir_ == "0x70":
            h.unir(t, ["6", "7", "8"], "power:GND")
        else:
            h.a_power(t, "6", "power:+5V", largo=2 * G)
            h.unir(t, ["8", "7"], "power:GND")
        for ch in range(8):
            if ch in TCA[dir_]:
                art = TCA[dir_][ch]
                h.a_label(t, f"D{ch}", "SDA_" + art, 3 * G)
                h.a_label(t, f"C{ch}", "SCL_" + art, 3 * G)
            else:
                h.a_nc(t, f"D{ch}")
                h.a_nc(t, f"C{ch}")
        # AS5600 de este multiplexor: 2 filas x 3
        arts = list(TCA[dir_].items())
        for i, (ch, art) in enumerate(arts):
            x, y = next(celdas)
            e = h.comp("Nova:Modulo_AS5600", f"U{next(refs)}", "AS5600", x, y)
            h.a_power(e, "1", "power:+5V")
            h.a_power(e, "3", "power:GND")
            h.a_label(e, "5", "SCL_" + art, 2 * G)
            h.a_label(e, "6", "SDA_" + art, 2 * G)
            for n in ("2", "4", "7"):
                h.a_nc(e, n)
            h.texto(legible(art) + f"\n{dir_} · canal {ch}", x - 11.43, y + 21.59)
    h.texto("Cada AS5600 tiene la dirección fija 0x36; el TCA9548A abre un solo canal a la vez.\n"
            "Las resistencias de pull-up del bus están en los módulos.", 15.24, 185.42)
    return h


# ----------------------------------------------------------------------------- hoja 3
def hoja_potenciometros():
    h = Hoja("potenciometros.kicad_sch", "Potenciómetros y multiplexor analógico",
             ["Hoja 3/3: 12 potenciómetros de 10 kΩ, seguidores de tensión y multiplexor CD74HC4067",
              "Cada señal pasa por un seguidor de tensión (1/4 de LM324) antes del multiplexor",
              "El Arduino elige el canal con D4-D7 (S0-S3) y lee la salida en A0 (ADC de 10 bits, 5 V)",
              "Mapa de canales: firmware movimiento_suspendido_11_servos y sensores_robot.json"], 3)
    m = h.comp("Nova:Modulo_CD74HC4067", "U16", "CD74HC4067", 40.64, 96.52)
    h.a_power(m, "7", "power:+5V")
    h.a_power(m, "8", "power:GND")
    h.a_label(m, "1", "MUX_SIG", 2 * G, glob=True)
    for i in range(4):
        h.a_label(m, str(2 + i), f"MUX_S{i}", 2 * G, glob=True)
    h.a_power(m, "6", "power:GND", largo=2 * G)
    for ch in range(16):
        if ch in MUX:
            h.a_label(m, f"C{ch}", "MUX_C%d" % ch, 3 * G)
        else:
            h.a_nc(m, f"C{ch}")
    # seguidores y potenciómetros
    for ch in range(12):
        col, fila = divmod(ch, 6)
        x = 132.08 + col * 96.52
        y = 30.48 + fila * 25.4
        chip, unidad = divmod(ch, 4)
        ref = f"U{17 + chip}"
        a = h.comp("Amplifier_Operational:LM324", ref, "LM324", x, y, unidad=unidad + 1)
        n_mas, n_menos, n_sal = {1: ("3", "2", "1"), 2: ("5", "6", "7"), 3: ("10", "9", "8"), 4: ("12", "13", "14")}[unidad + 1]
        ps, _ = a.pin(n_sal)
        pm, _ = a.pin(n_menos)
        pp, _ = a.pin(n_mas)
        # realimentación: salida -> entrada inversora
        c1 = (ps[0] + G, ps[1])
        h.wire(ps, c1)
        h.junction(c1)
        h.wire(c1, (c1[0], pm[1] + 2 * G))
        h.wire((c1[0], pm[1] + 2 * G), (pm[0] - G, pm[1] + 2 * G))
        h.wire((pm[0] - G, pm[1] + 2 * G), (pm[0] - G, pm[1]))
        h.wire((pm[0] - G, pm[1]), pm)
        # salida al multiplexor
        e = (c1[0] + 3 * G, c1[1])
        h.wire(c1, e)
        h.label("MUX_C%d" % ch, e, (1, 0))
        # potenciómetro a la izquierda, cursor hacia la derecha
        rv = h.comp("Device:R_Potentiometer", f"RV{ch + 1}", "10k", pp[0] - 7.62 - 3.81, pp[1], r=0,
                    pos_ref=(-2.54, -1.27, "right"), pos_valor=(-2.54, 1.27, "right"))
        pw, _ = rv.pin("2")
        h.wire(pw, pp)
        h.a_power(rv, "1", "power:+5V")
        h.a_power(rv, "3", "power:GND")
        h.texto(legible(MUX[ch]), c1[0] + 0.5, y - 3.81, 1.0)
    # alimentación de los LM324
    for k in range(3):
        a = h.comp("Amplifier_Operational:LM324", f"U{17 + k}", "LM324", 30.48 + k * 20.32, 160.02, unidad=5,
                   pos_ref=(0, -1.27, "left"), pos_valor=(0, 1.27, "left"))
        h.a_power(a, "4", "power:+5V")
        h.a_power(a, "11", "power:GND")
    h.texto("Alimentación de los tres LM324: 5 V y GND del Arduino.\nSeguidor: salida unida a la entrada (−); "
            "el cursor del potenciómetro entra por (+).", 15.24, 177.8)
    return h


def hoja_simbolo(nombre, archivo, x, y, w, hh, raiz_uuid, pagina):
    su = U()
    return su, ["sheet", ["at", f(x), f(y)], ["size", f(w), f(hh)], ["fields_autoplaced", "yes"],
                ["stroke", ["width", "0.1524"], ["type", "solid"]], ["fill", ["color", "0", "0", "0", "0.0000"]],
                ["uuid", q(su)],
                ["property", q("Sheetname"), q(nombre), ["at", f(x), f(y - 0.7), "0"],
                 ["effects", ["font", ["size", "1.27", "1.27"]], ["justify", "left", "bottom"]]],
                ["property", q("Sheetfile"), q(archivo), ["at", f(x), f(y + hh + 0.6), "0"],
                 ["effects", ["font", ["size", "1.27", "1.27"]], ["justify", "left", "top"]]],
                ["instances", ["project", q(PROYECTO), ["path", q("/" + raiz_uuid), ["page", q(str(pagina))]]]]]


def main():
    raiz = hoja_control()
    enc = hoja_encoders()
    pot = hoja_potenciometros()
    hijas = []
    for k, (h, nombre) in enumerate(((enc, "Encoders AS5600"), (pot, "Potenciómetros"))):
        su, s = hoja_simbolo(nombre, h.archivo, 15.24 + k * 43.18, 25.4, 35.56, 10.16, raiz.uuid, k + 2)
        h.sheet_uuid = su
        hijas.append(s)
    raiz.texto("Hojas 2 y 3 (conectadas por las etiquetas globales SDA, SCL, MUX_S0-S3 y MUX_SIG):", 15.24, 15.24)
    for h, extra in ((raiz, hijas), (enc, ()), (pot, ())):
        texto = dump(h.sexp(raiz.uuid, extra))
        (AQUI / h.archivo).write_text(texto + "\n")
    libs = sorted({l.split(":")[0] for h in (raiz, enc, pot) for l in h.libs if not l.startswith("Nova:")})
    filas = [f'  (lib (name "{l}")(type "KiCad")(uri "{LIBDIR}/{l}.kicad_sym")(options "")(descr ""))' for l in libs]
    filas.append('  (lib (name "Nova")(type "KiCad")(uri "${KIPRJMOD}/Nova.kicad_sym")(options "")(descr "Módulos del Nova Spot Micro"))')
    (AQUI / "sym-lib-table").write_text("(sym_lib_table\n  (version 7)\n" + "\n".join(filas) + "\n)\n")
    nova = [["kicad_symbol_lib", ["version", "20231120"], ["generator", q("kicad_symbol_editor")], ["generator_version", q("8.0")]]]
    for nombre, s in MODULOS.items():
        s2 = copy.deepcopy(s)
        s2[1] = q(nombre)
        nova[0].append(s2)
    (AQUI / "Nova.kicad_sym").write_text(dump(nova[0]) + "\n")
    (AQUI / f"{PROYECTO}.kicad_pro").write_text('{"meta": {"filename": "nova.kicad_pro", "version": 1}}\n')
    print("Esquemáticos generados en", AQUI)


if __name__ == "__main__":
    main()
