"""Guía de estudio: de dónde sale cada ecuación de la sustentación (cinemática, dinámica,
actuador, marchas, aprendizaje por refuerzo, PPO, observación y recompensa), con figuras.

Genera un PDF A4 con matplotlib (sin LaTeX). Los valores numéricos salen de
03_ROS2/nova_gait_controller/nova_gait_controller/kinematics.py (longitudes, postura de pie),
03_ROS2/nova_sm3_description/mujoco/nova_sm3_real.xml (masas nominales) y de las notas
de la sustentación (pesos de la recompensa, parámetros de PPO y del actuador).

Uso:  python3 explicacion_ecuaciones.py [salida.pdf]
"""
import re
import sys
from math import acos, atan2, cos, sin, sqrt, pi

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np
from matplotlib.backends.backend_pdf import PdfPages
from matplotlib.patches import Arc, FancyArrowPatch, FancyBboxPatch, Rectangle, Circle, Polygon

plt.rcParams["mathtext.fontset"] = "stix"
plt.rcParams["font.family"] = "STIXGeneral"

SALIDA = sys.argv[1] if len(sys.argv) > 1 else "Explicacion_ecuaciones_sustentacion.pdf"

NAVY, AZUL, ROJO, VERDE, NAR, MAG, GRIS, TINTA = (
    "#14284b", "#2a6db0", "#c0392b", "#2e8b57", "#d9822b", "#8e44ad", "#7f8c8d", "#1b1b1b")
TINTE = "#eef3fa"
AMAR = "#fff6df"

# ---------------------------------------------------------------- datos del robot
LC, LF, LT = 0.0381, 0.10795, 0.13589          # m (medidas)
QC0, QF0, QT0 = 0.10, 0.42, -0.84               # postura de pie (rad)
M_FEMUR, M_TIBIA, M_PIE = 0.12, 0.14, 0.03      # kg (nominales del MJCF)
M_TOTAL = 1.20 + 4 * (0.12 + 0.12 + 0.14 + 0.03)
G = 9.81


def directa(qc, qf, qt, s):
    Q = qf + qt
    x = -LF * sin(qf) - LT * sin(Q)
    zp = -LF * cos(qf) - LT * cos(Q)
    a = s * qc
    y = cos(a) * s * LC - sin(a) * zp
    z = sin(a) * s * LC + cos(a) * zp
    return x, y, z, zp


def inversa(x, y, z, s):
    zp = -sqrt(y * y + z * z - LC * LC)
    qc = (atan2(z, y) - atan2(zp, s * LC)) / s
    d, b = -zp, -x
    D = (d * d + b * b - LF ** 2 - LT ** 2) / (2 * LF * LT)
    qt = -acos(D)
    qf = atan2(b, d) - atan2(LT * sin(qt), LF + LT * cos(qt))
    return qc, qf, qt, zp, D


# ---------------------------------------------------------------- motor de páginas
W, H = 8.27, 11.69
MX = 0.75            # margen lateral (pulgadas)
ANCHO = W - 2 * MX


class Doc:
    def __init__(self, ruta):
        self.pdf = PdfPages(ruta)
        self.fig = None
        self.n = 0
        self.seccion = ""

    def nueva(self):
        if self.fig is not None:
            self.pdf.savefig(self.fig)
            plt.close(self.fig)
        self.fig = plt.figure(figsize=(W, H))
        self.r = self.fig.canvas.get_renderer()
        self.n += 1
        self.y = H - 0.65
        self.fig.add_artist(Rectangle((0, 1 - 0.18 / H), 1, 0.18 / H, transform=self.fig.transFigure,
                                      color=NAVY, lw=0))
        self.fig.text(MX / W, 0.35 / H, self.seccion, size=8.5, color=GRIS)
        self.fig.text(1 - MX / W, 0.35 / H, str(self.n), size=8.5, color=GRIS, ha="right")

    def cerrar(self):
        self.pdf.savefig(self.fig)
        plt.close(self.fig)
        self.pdf.close()

    def hay(self, h):
        if self.fig is None or self.y - h < 0.7:
            self.nueva()

    # ------------------------------------------------ medición y ajuste de líneas
    def _ancho(self, txt, size, weight="normal"):
        t = self.fig.text(0, 0, txt, size=size, weight=weight)
        w = t.get_window_extent(self.r).width / self.fig.dpi
        t.remove()
        return w

    def _lineas(self, txt, size, ancho, weight="normal"):
        fichas = re.findall(r"\$[^$]*\$[^\s$]*|\S+", txt)
        lineas, act = [], ""
        for f in fichas:
            cand = f if not act else act + " " + f
            if self._ancho(cand, size, weight) <= ancho or not act:
                act = cand
            else:
                lineas.append(act)
                act = f
        if act:
            lineas.append(act)
        return lineas

    def _alto(self, linea, size):
        return size / 72 * (1.75 if ("\\frac" in linea or "\\dfrac" in linea or "\\sum" in linea)
                            else 1.42)

    # ------------------------------------------------ bloques
    def portada(self, titulo, sub, lineas):
        self.nueva()
        f = self.fig
        f.add_artist(Rectangle((0, 0.62), 1, 0.25, transform=f.transFigure, color=NAVY, lw=0))
        f.text(0.5, 0.78, titulo, size=24, color="white", ha="center", weight="bold")
        f.text(0.5, 0.72, sub, size=13, color="#dfe7f3", ha="center")
        f.text(0.5, 0.665, "Nova Spot Micro · PPO residual · Proyecto de Grado II", size=11,
               color="#dfe7f3", ha="center")
        self.y = H * 0.57
        for l in lineas:
            self.parrafo(l, size=11)

    def titulo(self, txt, nivel=1):
        size = 17 if nivel == 1 else 13
        self.hay(0.9 if nivel == 1 else 0.6)
        if nivel == 1:
            self.y -= 0.12
        self.fig.text(MX / W, self.y / H, txt, size=size, color=NAVY if nivel == 1 else AZUL,
                      weight="bold", va="top")
        self.y -= size / 72 * 1.35
        if nivel == 1:
            self.fig.add_artist(plt.Line2D([MX / W, 1 - MX / W], [self.y / H + 0.004] * 2,
                                           transform=self.fig.transFigure, color=NAVY, lw=1.2))
            self.y -= 0.12
        else:
            self.y -= 0.03

    def parrafo(self, txt, size=10.5, color=TINTA, sangria=0.0, vineta=None, ancho=None,
                weight="normal"):
        ancho = (ancho or ANCHO) - sangria
        lineas = self._lineas(txt, size, ancho - (0.18 if vineta else 0), weight)
        for i, l in enumerate(lineas):
            h = self._alto(l, size)
            self.hay(h)
            x = MX + sangria
            if vineta and i == 0:
                self.fig.text(x / W, self.y / H, vineta, size=size, color=AZUL, va="top")
            self.fig.text((x + (0.18 if vineta else 0)) / W, self.y / H, l, size=size, color=color,
                          va="top", weight=weight)
            self.y -= h
        self.y -= 0.06

    def vinetas(self, items, size=10.5, sangria=0.1):
        for it in items:
            self.parrafo(it, size=size, sangria=sangria, vineta="•")

    def simbolos(self, filas, size=10.3, col=1.55):
        """Tabla símbolo → significado."""
        for sim, exp in filas:
            lineas = self._lineas(exp, size, ANCHO - col - 0.1)
            hs = [self._alto(l, size) for l in lineas]
            self.hay(sum(hs[:2]))
            self.fig.text((MX + 0.1) / W, self.y / H, sim, size=size + 1.5, color=MAG, va="top")
            for l, h in zip(lineas, hs):
                self.hay(h)
                self.fig.text((MX + col) / W, self.y / H, l, size=size, color=TINTA, va="top")
                self.y -= h
            self.y -= 0.05
        self.y -= 0.05

    def ecuacion(self, tex, size=15, etiqueta=None, alto=None):
        alto = alto or (size / 72 * (2.4 if ("frac" in tex or "sum" in tex) else 1.9))
        self.hay(alto + 0.12)
        f = self.fig
        f.add_artist(FancyBboxPatch(((MX) / W, (self.y - alto) / H), ANCHO / W, alto / H,
                                    boxstyle="round,pad=0.0,rounding_size=0.006",
                                    transform=f.transFigure, fc=TINTE, ec="#c5d4ea", lw=0.8))
        f.text(0.5, (self.y - alto / 2) / H, tex, size=size, ha="center", va="center", color=NAVY)
        if etiqueta:
            f.text((W - MX - 0.1) / W, (self.y - alto / 2) / H, etiqueta, size=9, ha="right",
                   va="center", color=GRIS)
        self.y -= alto + 0.12

    def matriz(self, partes, size=14, alto=None, sep=0.35):
        """partes: lista de str (texto/mathtext) o listas de filas [[a,b],[c,d]] (matriz)."""
        f = self.fig
        filas_max = max((len(p) for p in partes if isinstance(p, list)), default=1)
        alto = alto or (0.38 * filas_max + 0.3)
        self.hay(alto + 0.12)
        f.add_artist(FancyBboxPatch((MX / W, (self.y - alto) / H), ANCHO / W, alto / H,
                                    boxstyle="round,pad=0.0,rounding_size=0.006",
                                    transform=f.transFigure, fc=TINTE, ec="#c5d4ea", lw=0.8))
        yc = self.y - alto / 2
        # medir anchos
        bloques = []
        for p in partes:
            if isinstance(p, list):
                ncol = len(p[0])
                anchos = [max(self._ancho(fila[c], size) for fila in p) for c in range(ncol)]
                bloques.append(("m", p, anchos, sum(anchos) + 0.3 * (ncol - 1) + 0.3))
            else:
                bloques.append(("t", p, None, self._ancho(p, size) + 0.15))
        total = sum(b[3] for b in bloques)
        x = W / 2 - total / 2
        for tipo, p, anchos, w in bloques:
            if tipo == "t":
                f.text((x + 0.07) / W, yc / H, p, size=size, va="center", color=NAVY)
            else:
                n = len(p)
                hfila = 0.38
                ytop = yc + hfila * n / 2
                for lado, xb in (("i", x + 0.08), ("d", x + w - 0.08)):
                    dx = 0.06 if lado == "i" else -0.06
                    f.add_artist(plt.Line2D([(xb + dx) / W, xb / W, xb / W, (xb + dx) / W],
                                            [ytop / H, ytop / H, (ytop - hfila * n) / H,
                                             (ytop - hfila * n) / H], transform=f.transFigure,
                                            color=NAVY, lw=1.1))
                for i, fila in enumerate(p):
                    xx = x + 0.15
                    for c, el in enumerate(fila):
                        f.text((xx + anchos[c] / 2) / W, (ytop - hfila * (i + 0.5)) / H, el, size=size,
                               ha="center", va="center", color=NAVY)
                        xx += anchos[c] + 0.3
            x += w
        self.y -= alto + 0.12

    def idea(self, txt, titulo="Idea clave", color=NAR):
        size = 10.3
        lineas = self._lineas(txt, size, ANCHO - 0.4)
        alto = sum(self._alto(l, size) for l in lineas) + 0.42
        self.hay(alto + 0.1)
        f = self.fig
        f.add_artist(FancyBboxPatch((MX / W, (self.y - alto) / H), ANCHO / W, alto / H,
                                    boxstyle="round,pad=0.0,rounding_size=0.006",
                                    transform=f.transFigure, fc=AMAR, ec=color, lw=1.0))
        f.text((MX + 0.18) / W, (self.y - 0.1) / H, titulo, size=10, color=color, weight="bold",
               va="top")
        yy = self.y - 0.33
        for l in lineas:
            f.text((MX + 0.2) / W, yy / H, l, size=size, color=TINTA, va="top")
            yy -= self._alto(l, size)
        self.y -= alto + 0.14

    def figura(self, alto, dibujar, ancho=None, pie=None, x0=None, n=1, datos=False):
        """Añade 1..n ejes lado a lado; dibujar recibe el eje (o la lista de ejes)."""
        alto_total = alto + (0.32 if pie else 0.08)
        self.hay(alto_total)
        ancho = ancho or ANCHO
        x0 = MX + (ANCHO - ancho) / 2 if x0 is None else x0
        sep = 0.35
        w1 = (ancho - sep * (n - 1)) / n
        if datos:   # deja sitio a títulos y rótulos de los ejes
            ejes = [self.fig.add_axes([(x0 + k * (w1 + sep) + 0.55) / W, (self.y - alto + 0.45) / H,
                                       (w1 - 0.65) / W, (alto - 0.75) / H]) for k in range(n)]
        else:
            ejes = [self.fig.add_axes([(x0 + k * (w1 + sep)) / W, (self.y - alto) / H, w1 / W, alto / H])
                    for k in range(n)]
        dibujar(ejes[0] if n == 1 else ejes)
        self.y -= alto
        if pie:
            self.fig.text(0.5, (self.y - 0.06) / H, pie, size=9, color=GRIS, ha="center", va="top",
                          style="italic")
            self.y -= 0.32
        else:
            self.y -= 0.08


# ---------------------------------------------------------------- utilidades de dibujo
def limpio(ax, igual=True):
    ax.set_xticks([]); ax.set_yticks([])
    for s in ax.spines.values():
        s.set_visible(False)
    if igual:
        ax.set_aspect("equal")


def flecha(ax, p, q, color=TINTA, lw=1.4, estilo="-|>", ms=12, ls="-", z=3):
    ax.add_patch(FancyArrowPatch(p, q, arrowstyle=estilo, mutation_scale=ms, color=color, lw=lw,
                                 linestyle=ls, zorder=z, shrinkA=0, shrinkB=0))


def arco(ax, c, r, a1, a2, color, etiqueta=None, dr=1.35, size=12, flecha_fin=True):
    a1, a2 = (a1, a2) if a1 <= a2 else (a2, a1)
    ax.add_patch(Arc(c, 2 * r, 2 * r, theta1=a1, theta2=a2, color=color, lw=1.5, zorder=4))
    if etiqueta:
        m = np.deg2rad((a1 + a2) / 2)
        ax.text(c[0] + dr * r * cos(m), c[1] + dr * r * sin(m), etiqueta, color=color, size=size,
                ha="center", va="center", zorder=5)


def eslabon(ax, p, q, color, lw=6, z=2):
    ax.plot([p[0], q[0]], [p[1], q[1]], color=color, lw=lw, solid_capstyle="round", zorder=z)


def junta(ax, p, color=NAVY, r=5, z=5):
    ax.add_patch(Circle(p, r, fc="white", ec=color, lw=2, zorder=z))


def deg(a):
    return np.rad2deg(a)


# ================================================================ figuras de cinemática
def pata_sagital():
    qf, qt = QF0, QT0
    Q = qf + qt
    H0 = np.array([0.0, 0.0])
    K = H0 + 1000 * np.array([-LF * sin(qf), -LF * cos(qf)])
    P = K + 1000 * np.array([-LT * sin(Q), -LT * cos(Q)])
    return H0, K, P, Q


def fig_directa(ax):
    H0, K, P, Q = pata_sagital()
    limpio(ax)
    # cuerpo
    ax.add_patch(Rectangle((-70, -8), 140, 30, fc="#dfe6ef", ec=NAVY, lw=1, zorder=1))
    ax.text(0, 30, "cuerpo (vista lateral, el robot avanza →)", ha="center", size=9, color=GRIS)
    eslabon(ax, H0, K, AZUL)
    eslabon(ax, K, P, VERDE)
    junta(ax, H0); junta(ax, K)
    ax.add_patch(Circle(P, 6, color=ROJO, zorder=6))
    # verticales de referencia
    ax.plot([0, 0], [0, -120], ls=":", color=GRIS, lw=1)
    ax.plot([K[0], K[0]], [K[1], K[1] - 95], ls=":", color=GRIS, lw=1)
    ext = K + (K - H0) * 0.55
    ax.plot([K[0], ext[0]], [K[1], ext[1]], ls="--", color=AZUL, lw=0.9, alpha=0.6)
    af = deg(atan2(K[1], K[0]))
    at = deg(atan2(P[1] - K[1], P[0] - K[0]))
    arco(ax, H0, 55, af, -90, AZUL, r"$q_f$", size=13)
    arco(ax, K, 78, at, -90, NAR, r"$Q$", dr=1.22, size=13)
    arco(ax, K, 30, af, at, VERDE, r"$q_t$", dr=1.75, size=13)
    ax.text(*(H0 + K) / 2 + np.array([-38, 0]), r"$l_f$", color=AZUL, size=14)
    ax.text(*(K + P) / 2 + np.array([12, 0]), r"$l_t$", color=VERDE, size=14)
    ax.text(H0[0] + 8, H0[1] + 6, "cadera", size=9, color=NAVY)
    ax.text(K[0] - 52, K[1] - 4, "rodilla", size=9, color=NAVY)
    ax.text(P[0] + 10, P[1] - 4, "pie", size=9, color=ROJO)
    # cotas x y z_p
    ax.annotate("", (P[0], -250), (0, -250), arrowprops=dict(arrowstyle="<->", color=ROJO, lw=1.2))
    ax.text(P[0] / 2, -268, r"$x$", color=ROJO, ha="center", size=13)
    ax.annotate("", (95, P[1]), (95, 0), arrowprops=dict(arrowstyle="<->", color=ROJO, lw=1.2))
    ax.text(103, P[1] / 2, r"$z_p$", color=ROJO, size=13, va="center")
    ax.plot([P[0], 95], [P[1], P[1]], ls=":", color=ROJO, lw=0.8)
    # ejes
    flecha(ax, (-150, -40), (-110, -40), GRIS, 1)
    flecha(ax, (-150, -40), (-150, 0), GRIS, 1)
    ax.text(-105, -44, "x", size=10, color=GRIS); ax.text(-158, 4, "z", size=10, color=GRIS)
    ax.set_xlim(-165, 135); ax.set_ylim(-285, 45)


def fig_coxa(ax, inversa_modo=False):
    s = 1
    _, _, _, zp = directa(QC0, QF0, QT0, s)
    a = 0.28 if not inversa_modo else 0.28
    R = np.array([[cos(a), -sin(a)], [sin(a), cos(a)]])
    C0 = 1000 * np.array([s * LC, 0])
    F0 = 1000 * np.array([s * LC, zp])
    C = R @ C0
    F = R @ F0
    limpio(ax)
    ax.add_patch(Rectangle((-80, -6), 75, 28, fc="#dfe6ef", ec=NAVY, lw=1, zorder=1))
    ax.text(-42, 30, "cuerpo (vista frontal)", ha="center", size=9, color=GRIS)
    if not inversa_modo:
        ax.plot([0, C0[0], F0[0]], [0, C0[1], F0[1]], color=GRIS, lw=3, ls="--", alpha=0.6, zorder=1)
        ax.text(F0[0] - 6, F0[1] + 20, "sin girar\nla coxa", size=8.5, color=GRIS, ha="right")
    eslabon(ax, (0, 0), C, NAR, lw=6)
    eslabon(ax, C, F, AZUL, lw=6)
    junta(ax, (0, 0)); junta(ax, C, r=4)
    ax.add_patch(Circle(F, 6, color=ROJO, zorder=6))
    ax.text(C[0] / 2 - 2, C[1] / 2 + 14, r"$l_c$", color=NAR, size=14, ha="center")
    ax.text((C[0] + F[0]) / 2 + 12, (C[1] + F[1]) / 2, r"$|z_p|$", color=AZUL, size=13)
    if not inversa_modo:
        a0, a1 = deg(atan2(F0[1], F0[0])), deg(atan2(F[1], F[0]))
        arco(ax, (0, 0), 160, a0, a1, MAG)
        mm = np.deg2rad(a1)
        ax.text(160 * cos(mm) + 28, 160 * sin(mm) - 8, r"$a = s_i\,q_c$", color=MAG, size=12, va="center",
                bbox=dict(fc="white", ec="none", pad=1))
        ax.text(F[0] + 10, F[1] - 6, r"pie $(y,z)$", color=ROJO, size=11)
    else:
        ax.plot([0, F[0]], [0, F[1]], color=MAG, lw=1.6, ls="--", zorder=3)
        ax.text(F[0] / 2 - 75, F[1] / 2 - 20, r"$\sqrt{y^2+z^2}$", color=MAG, size=13)
        # ángulo recto en C
        u = (C - 0) / np.linalg.norm(C) * 12
        v = (F - C) / np.linalg.norm(F - C) * 12
        ax.add_patch(Polygon([C + u * 0 - u, C - u + v, C + v], closed=False, fill=False,
                             ec=TINTA, lw=0.9, zorder=6))
        ax.text(C[0] + 14, C[1] + 2, "90°", size=9, color=TINTA)
        arco(ax, (0, 0), 48, deg(atan2(F[1], F[0])), 0, ROJO, r"atan2$(z,y)$", dr=2.3, size=10.5)
        ax.text(F[0] + 10, F[1] - 6, r"pie $(y,z)$", color=ROJO, size=11)
        ax.plot([0, 120], [0, 0], ls=":", color=GRIS, lw=0.8)
    flecha(ax, (-130, -60), (-95, -60), GRIS, 1)
    flecha(ax, (-130, -60), (-130, -25), GRIS, 1)
    ax.text(-92, -64, "y", size=10, color=GRIS); ax.text(-137, -20, "z", size=10, color=GRIS)
    ax.set_xlim(-145, 160); ax.set_ylim(-250, 45)


def fig_ley_coseno(ax):
    H0, K, P, Q = pata_sagital()
    limpio(ax)
    eslabon(ax, H0, K, AZUL)
    eslabon(ax, K, P, VERDE)
    ax.plot([H0[0], P[0]], [H0[1], P[1]], color=MAG, lw=1.8, ls="--")
    junta(ax, H0); junta(ax, K)
    ax.add_patch(Circle(P, 6, color=ROJO, zorder=6))
    ax.text(*(H0 + K) / 2 + np.array([-38, 0]), r"$l_f$", color=AZUL, size=14)
    ax.text(*(K + P) / 2 + np.array([-36, -10]), r"$l_t$", color=VERDE, size=14)
    ax.text(*(H0 + P) / 2 + np.array([10, 0]), r"$r$", color=MAG, size=15)
    # ángulo interior en la rodilla
    a_kh = deg(atan2(H0[1] - K[1], H0[0] - K[0]))
    a_kp = deg(atan2(P[1] - K[1], P[0] - K[0]))
    arco(ax, K, 26, a_kp, a_kh, NAR, r"$\gamma$", dr=1.7, size=14)
    # ángulos en la cadera
    a_hp = deg(atan2(P[1], P[0]))
    a_hk = deg(atan2(K[1], K[0]))
    ax.plot([0, 0], [0, -140], ls=":", color=GRIS, lw=1)
    arco(ax, H0, 60, a_hk, a_hp, ROJO, r"$\beta$", dr=1.25, size=13)
    arco(ax, H0, 150, a_hp, -90, MAG, None)
    ax.text(14, -165, r"$\alpha \approx 0$ (pie casi debajo)", color=MAG, size=10)
    ax.text(K[0] - 52, K[1] - 4, "rodilla", size=9, color=NAVY)
    ax.text(10, 6, "cadera", size=9, color=NAVY)
    ax.text(P[0] + 10, P[1] - 4, "pie", size=9, color=ROJO)
    ax.set_xlim(-130, 110); ax.set_ylim(-245, 25)


def fig_jacobiano(ax):
    H0, K, P, Q = pata_sagital()
    limpio(ax)
    ax.axhline(P[1] - 6, color="#a0a0a0", lw=2)
    for xx in np.arange(-140, 120, 14):
        ax.plot([xx, xx - 8], [P[1] - 6, P[1] - 16], color="#b0b0b0", lw=0.8)
    eslabon(ax, H0, K, AZUL)
    eslabon(ax, K, P, VERDE)
    junta(ax, H0); junta(ax, K)
    ax.add_patch(Circle(P, 6, color=ROJO, zorder=6))
    flecha(ax, P, P + np.array([0, 75]), ROJO, 2)
    ax.text(P[0] + 8, P[1] + 60, r"$\mathbf{f}$ (suelo empuja)", color=ROJO, size=11)
    flecha(ax, P + np.array([-6, -26]), P + np.array([-66, -26]), NAR, 1.6)
    ax.text(P[0] - 64, P[1] - 46, r"$\dot{\mathbf{p}}$ (pie va atrás)", color=NAR, size=10.5)
    for c, lab, col in ((H0, r"$\tau_f$", AZUL), (K, r"$\tau_t$", VERDE)):
        ax.add_patch(FancyArrowPatch(c + np.array([20, 14]), c + np.array([-20, 14]),
                                     connectionstyle="arc3,rad=0.6", arrowstyle="-|>",
                                     mutation_scale=11, color=col, lw=1.5, zorder=6))
        ax.text(c[0] + 26, c[1] + 18, lab, color=col, size=13)
    ax.set_xlim(-150, 130); ax.set_ylim(P[1] - 60, 50)


def jacobiano_planar(qf, qt):
    Q = qf + qt
    return np.array([[-LF * cos(qf) - LT * cos(Q), -LT * cos(Q)],
                     [LF * sin(qf) + LT * sin(Q), LT * sin(Q)]])


# ================================================================ figuras de dinámica
def fig_lagrange(ax):
    H0, K, P, Q = pata_sagital()
    limpio(ax)
    ax.add_patch(Rectangle((-70, -8), 140, 30, fc="#dfe6ef", ec=NAVY, lw=1, zorder=1))
    ax.text(0, 30, "robot suspendido: la pata cuelga", ha="center", size=9, color=GRIS)
    eslabon(ax, H0, K, AZUL)
    eslabon(ax, K, P, VERDE)
    junta(ax, H0); junta(ax, K)
    c1 = (H0 + K) / 2
    c2 = (K + P) / 2
    for c, m, col, lab in ((c1, r"$m_1$", AZUL, r"$c_1$"), (c2, r"$m_2$", VERDE, r"$c_2$")):
        ax.add_patch(Circle(c, 7, fc=col, ec="white", lw=1.5, zorder=7))
        flecha(ax, c, c + np.array([0, -45]), GRIS, 1.3)
        ax.text(c[0] + 6, c[1] - 45, r"$m\,g$", size=10, color=GRIS)
        ax.text(c[0] - 34, c[1] + 2, m, size=13, color=col)
    # alturas
    ax.plot([-120, 120], [0, 0], ls=":", color=GRIS, lw=0.8)
    for c, col, lab in ((c1, AZUL, r"$z_1$"), (c2, VERDE, r"$z_2$")):
        xx = 110 if col == VERDE else 80
        ax.annotate("", (xx, c[1]), (xx, 0), arrowprops=dict(arrowstyle="<->", color=col, lw=1))
        ax.plot([c[0], xx], [c[1], c[1]], ls=":", color=col, lw=0.8)
        ax.text(xx + 6, c[1] / 2, lab, size=12, color=col, va="center")
    # velocidad
    flecha(ax, c2, c2 + np.array([-50, -14]), NAR, 1.5)
    ax.text(c2[0] - 72, c2[1] - 30, r"$\mathbf{v}_2,\ \omega_2$", size=11, color=NAR)
    ax.set_xlim(-130, 140); ax.set_ylim(-240, 45)


def fig_base_flotante(ax):
    limpio(ax)
    ax.axhline(-150, color="#a0a0a0", lw=2)
    for xx in np.arange(-260, 260, 18):
        ax.plot([xx, xx - 10], [-150, -162], color="#b0b0b0", lw=0.8)
    ax.add_patch(FancyBboxPatch((-120, 0), 240, 45, boxstyle="round,pad=2,rounding_size=8",
                                fc="#dfe6ef", ec=NAVY, lw=1.5, zorder=2))
    ax.text(0, 22, "cuerpo: 6 coordenadas SIN motor", ha="center", va="center", size=9.5, color=NAVY)
    for hx, sgn in ((-95, 1), (95, 1)):
        K = (hx - 28, -70)
        Pp = (hx + 8, -150)
        eslabon(ax, (hx, 0), K, AZUL, lw=5)
        eslabon(ax, K, Pp, VERDE, lw=5)
        junta(ax, (hx, 0), r=6); junta(ax, K, r=6)
        flecha(ax, Pp, (Pp[0] + 12, Pp[1] + 70), ROJO, 2)
        ax.text(Pp[0] + 16, Pp[1] + 52, r"$\lambda$", size=15, color=ROJO)
        ax.add_patch(FancyArrowPatch((hx + 16, 10), (hx - 16, 10), connectionstyle="arc3,rad=0.7",
                                     arrowstyle="-|>", mutation_scale=10, color=MAG, lw=1.4, zorder=6))
        ax.text(hx + 20, -12, r"$\tau$", size=14, color=MAG)
    flecha(ax, (0, 0), (0, -70), GRIS, 2)
    ax.text(6, -60, r"$m\,\mathbf{g}$", size=13, color=GRIS)
    ax.add_patch(Circle((0, 0), 5, fc=TINTA, zorder=7))
    flecha(ax, (-230, -150), (-6, -2), NAR, 1.2, ls="--")
    ax.text(-200, -60, r"$\mathbf{r}_B$", size=14, color=NAR)
    ax.add_patch(FancyArrowPatch((140, 40), (140, 0), connectionstyle="arc3,rad=-0.8",
                                 arrowstyle="-|>", mutation_scale=11, color=NAR, lw=1.4))
    ax.text(160, 18, r"$\eta_B$ (alabeo, cabeceo, guiñada)", size=10.5, color=NAR)
    ax.set_xlim(-250, 330); ax.set_ylim(-170, 70)


# ================================================================ actuador
def fig_actuador(ejes):
    dt = 0.03
    t = np.arange(0, 2.0, dt)
    nom = 12 * np.sin(2 * pi * 1.0 * t)          # grados
    nom[t > 1.25] = 12 * np.sin(2 * pi * 1.0 * 1.25)  # se queda quieto (cambios pequeños)
    nom[t > 1.25] += 0.12 * np.sin(2 * pi * 3 * t[t > 1.25])
    # 1 límite 3°/orden
    lim = np.zeros_like(nom)
    prev = 0.0
    for k, v in enumerate(nom * 1.8):            # orden amplificada para que se vea el recorte
        prev = prev + np.clip(v - prev, -3, 3)
        lim[k] = prev
    # 2 ganancia
    g = 0.82
    gan = g * lim
    # 3 zona muerta
    zm = np.zeros_like(gan)
    prev = 0.0
    for k, v in enumerate(gan):
        if abs(v - prev) >= 0.42:
            prev = v
        zm[k] = prev
    # 4 retardo
    d = 3
    ret = np.r_[np.zeros(d), zm[:-d]]
    paneles = [
        (nom * 1.8, lim, "1) Límite de cambio: máx. 3° por orden", "pedido", "enviado"),
        (lim, gan, "2) Ganancia: el servo hace solo una fracción $g_j$", "orden", "efectiva"),
        (gan, zm, "3) Zona muerta: si el cambio < 0,42° no se mueve", "antes", "después"),
        (zm, ret, "4) Retardo: ejecuta la orden de $d$ pasos atrás", "orden", "ejecutada"),
    ]
    for ax, (a, b, tit, la, lb) in zip(ejes, paneles):
        ax.plot(t, a, color=GRIS, lw=1.4, ls="--", label=la)
        ax.plot(t, b, color=ROJO, lw=1.6, drawstyle="steps-post", label=lb)
        ax.set_title(tit, size=9.5, color=NAVY, loc="left")
        ax.tick_params(labelsize=7.5)
        ax.set_xlabel("tiempo (s)", size=8)
        ax.set_ylabel("ángulo (°)", size=8)
        ax.legend(fontsize=7.5, loc="lower left", frameon=False)
        ax.grid(alpha=0.25)
        for s in ("top", "right"):
            ax.spines[s].set_visible(False)
    ejes[2].set_xlim(1.0, 2.0)
    ejes[2].set_ylim(gan[t > 1.0].min() - 1, gan[t > 1.0].max() + 1)


# ================================================================ marchas
MARCHAS = [
    ("Gateo  (β = 0,75)", 0.75, {"FL": 0.75, "FR": 0.25, "RL": 0.00, "RR": 0.50}),
    ("Trote  (β = 0,5)", 0.5, {"FL": 0.0, "FR": 0.5, "RL": 0.5, "RR": 0.0}),
    ("Pace  (β = 0,5)", 0.5, {"FL": 0.0, "FR": 0.5, "RL": 0.0, "RR": 0.5}),
    ("Galope  (β = 0,4)", 0.4, {"FL": 0.6, "FR": 0.5, "RL": 0.0, "RR": 0.1}),
]


def fig_apoyos(ejes):
    patas = ["FL", "FR", "RL", "RR"]
    t = np.linspace(0, 2, 801)
    for ax, (nom, beta, desf) in zip(ejes, MARCHAS):
        for i, p in enumerate(patas):
            fase = (t + desf[p]) % 1.0
            apoyo = fase < beta
            yy = 3 - i
            ini = None
            for k in range(len(t)):
                if apoyo[k] and ini is None:
                    ini = t[k]
                if (not apoyo[k] or k == len(t) - 1) and ini is not None:
                    ax.add_patch(Rectangle((ini, yy - 0.35), t[k] - ini, 0.7, fc=AZUL, ec="none"))
                    ini = None
            ax.add_patch(Rectangle((0, yy - 0.35), 2, 0.7, fc="none", ec="#c0c0c0", lw=0.6))
        ax.set_yticks(range(4)); ax.set_yticklabels(patas[::-1], size=8)
        ax.set_xlim(0, 2); ax.set_ylim(-0.6, 3.6)
        ax.set_xticks([0, 0.5, 1, 1.5, 2]); ax.tick_params(labelsize=7.5)
        ax.set_xlabel("ciclos  (t / T)", size=8)
        ax.set_title(nom, size=10, color=NAVY, loc="left")
        ax.axvline(1, color=ROJO, lw=0.8, ls=":")
        for s in ("top", "right", "left"):
            ax.spines[s].set_visible(False)


def fig_trayectoria(ax):
    beta = 0.5
    a, at = np.deg2rad(12), np.deg2rad(12)
    fase = np.linspace(0, 1, 400)
    o = np.where(fase < beta, a * (1 - 2 * fase / beta),
                 a * (-1 + (1 - np.cos(pi * (fase - beta) / (1 - beta)))))
    lift = np.where(fase < beta, 0, at * np.sin(pi * (fase - beta) / (1 - beta)))
    ax.axvspan(0, beta, color=AZUL, alpha=0.08)
    ax.axvspan(beta, 1, color=NAR, alpha=0.08)
    ax.plot(fase, deg(o), color=AZUL, lw=2, label=r"desfase del fémur  $o(\varphi)$")
    ax.plot(fase, deg(lift), color=VERDE, lw=2, label=r"flexión de tibia  $\ell(\varphi)$")
    ax.text(beta / 2, 13.5, "APOYO: empuja hacia atrás\n(recta, velocidad constante)", ha="center",
            size=8.5, color=AZUL)
    ax.text((1 + beta) / 2, 13.5, "VUELO: vuelve adelante\n(coseno) y levanta (seno)", ha="center",
            size=8.5, color=NAR)
    ax.set_xlabel(r"fase de la pata  $\varphi$", size=9)
    ax.set_ylabel("grados", size=9)
    ax.set_ylim(-14, 18)
    ax.tick_params(labelsize=8)
    ax.legend(fontsize=8.5, loc="lower left", frameon=False)
    ax.grid(alpha=0.25)
    for s in ("top", "right"):
        ax.spines[s].set_visible(False)


# ================================================================ RL / PPO
def caja_txt(ax, x, y, w, h, txt, fc, ec, size=11, color=TINTA):
    ax.add_patch(FancyBboxPatch((x, y), w, h, boxstyle="round,pad=0.02,rounding_size=0.08",
                                fc=fc, ec=ec, lw=1.5))
    ax.text(x + w / 2, y + h / 2, txt, ha="center", va="center", size=size, color=color)


def fig_bucle_rl(ax):
    limpio(ax)
    caja_txt(ax, 0.3, 1.6, 3.0, 1.3, "AGENTE\n(red PPO)", TINTE, AZUL, 12, NAVY)
    caja_txt(ax, 6.2, 1.6, 3.2, 1.3, "ENTORNO\n(robot en MuJoCo)", "#eaf5ee", VERDE, 12, NAVY)
    flecha(ax, (3.3, 2.6), (6.2, 2.6), MAG, 1.8)
    ax.text(4.75, 2.78, r"acción $a_t$  (12 correcciones)", ha="center", size=10, color=MAG)
    flecha(ax, (6.2, 1.95), (3.3, 1.95), AZUL, 1.8)
    ax.text(4.75, 1.62, r"estado $s_{t+1}$  (22 datos)", ha="center", size=10, color=AZUL)
    flecha(ax, (7.8, 1.6), (7.8, 0.6), ROJO, 1.5, estilo="-")
    ax.plot([7.8, 1.8], [0.6, 0.6], color=ROJO, lw=1.5)
    flecha(ax, (1.8, 0.6), (1.8, 1.6), ROJO, 1.5)
    ax.text(4.75, 0.28, r"recompensa $r_{t+1}$  (¿qué tan bien fue el paso?)", ha="center", size=10,
            color=ROJO)
    ax.text(4.75, 3.35, "se repite cada 30 ms", ha="center", size=9, color=GRIS, style="italic")
    ax.set_xlim(0, 9.7); ax.set_ylim(0, 3.6)


def fig_descuento(ax):
    k = np.arange(0, 400)
    ax.fill_between(k * 0.03, 0.99 ** k, color=AZUL, alpha=0.25, step="post")
    ax.plot(k * 0.03, 0.99 ** k, color=AZUL, lw=1.8)
    ax.axvline(100 * 0.03, color=ROJO, ls="--", lw=1)
    ax.text(3.1, 0.75, "≈ 100 pasos = 3 s\n(horizonte efectivo\n$1/(1-\\gamma)$)", size=8.5, color=ROJO)
    ax.set_xlabel("tiempo hacia el futuro (s)", size=9)
    ax.set_ylabel(r"peso $\gamma^k$", size=9)
    ax.set_title(r"¿Cuánto vale una recompensa futura?  $\gamma = 0{,}99$", size=10, color=NAVY,
                 loc="left")
    ax.tick_params(labelsize=8)
    ax.grid(alpha=0.25)
    for s in ("top", "right"):
        ax.spines[s].set_visible(False)


def fig_clip(ejes):
    rho = np.linspace(0.4, 1.6, 400)
    eps = 0.2
    for ax, A, tit in ((ejes[0], 1.0, r"$\hat{A}_t > 0$: la acción fue MEJOR de lo esperado"),
                       (ejes[1], -1.0, r"$\hat{A}_t < 0$: la acción fue PEOR de lo esperado")):
        sin_clip = rho * A
        L = np.minimum(rho * A, np.clip(rho, 1 - eps, 1 + eps) * A)
        ax.plot(rho, sin_clip, color=GRIS, ls="--", lw=1.2, label=r"$\rho_t\,\hat{A}_t$ (sin recorte)")
        ax.plot(rho, L, color=ROJO, lw=2.4, label=r"$L^{CLIP}$")
        ax.axvspan(1 - eps, 1 + eps, color=VERDE, alpha=0.10)
        ax.axvline(1, color=TINTA, lw=0.7)
        ax.text(0.6, 0.04 if A > 0 else 0.96, "zona ±20 %", transform=ax.transAxes,
                ha="center", va="bottom" if A > 0 else "top", size=8.5, color=VERDE)
        ax.set_xlabel(r"$\rho_t = \pi_{nueva}/\pi_{vieja}$", size=9.5)
        ax.set_title(tit, size=9.3, color=NAVY, loc="left")
        if A > 0:
            ax.legend(fontsize=8, frameon=False, loc="upper left")
        ax.tick_params(labelsize=8)
        ax.grid(alpha=0.25)
        for s in ("top", "right"):
            ax.spines[s].set_visible(False)


def fig_red(ax):
    limpio(ax, igual=False)
    capas = [(22, "entrada\n$s_t$ (22)"), (64, "capa 1\n64 · tanh"), (64, "capa 2\n64 · tanh"),
             (12, "salida actor\n$\\mu$ (12)")]
    xs = [0.5, 2.3, 4.1, 5.9]
    vis = [8, 10, 10, 6]
    pos = []
    for (n, lab), x, v in zip(capas, xs, vis):
        ys = np.linspace(0.6, 3.4, v)
        pos.append([(x, y) for y in ys])
        ax.text(x, 3.75, lab, ha="center", va="bottom", size=9, color=NAVY)
    for A, B in zip(pos[:-1], pos[1:]):
        for p in A:
            for q in B:
                ax.plot([p[0], q[0]], [p[1], q[1]], color="#b9c6d8", lw=0.35, zorder=1)
    cols = [AZUL, MAG, MAG, ROJO]
    for P, c in zip(pos, cols):
        for p in P:
            ax.add_patch(Circle(p, 0.08, fc="white", ec=c, lw=1.3, zorder=3))
    ax.text(xs[3] + 0.45, 2.0, "× 0,08 rad\n(coxas = 0)", size=8.5, color=ROJO, va="center")
    caja_txt(ax, 4.6, 0.0, 1.9, 0.38, "crítico: igual → $V(s)$", "#f3eefa", MAG, 8.5)
    ax.set_xlim(0, 7.2); ax.set_ylim(-0.1, 4.4)


def fig_tanh(ax):
    x = np.linspace(-4, 4, 300)
    ax.plot(x, np.tanh(x), color=MAG, lw=2)
    ax.axhline(1, color=GRIS, ls=":", lw=0.8); ax.axhline(-1, color=GRIS, ls=":", lw=0.8)
    ax.set_title(r"$\tanh(x)$: comprime todo a $(-1,1)$", size=9.5, color=NAVY, loc="left")
    ax.tick_params(labelsize=8)
    ax.grid(alpha=0.25)
    for s in ("top", "right"):
        ax.spines[s].set_visible(False)


def fig_fase_circulo(ax):
    limpio(ax)
    th = np.linspace(0, 2 * pi, 200)
    ax.plot(np.cos(th), np.sin(th), color="#c0c8d8", lw=2)
    for f, c, lab in ((0.0, VERDE, r"$\varphi=0$"), (0.25, AZUL, "0,25"), (0.5, AZUL, "0,5"),
                      (0.75, AZUL, "0,75"), (0.97, ROJO, r"$\varphi=0{,}97$")):
        p = (cos(2 * pi * f), sin(2 * pi * f))
        ax.add_patch(Circle(p, 0.07, color=c, zorder=4))
        off = 1.32 if f != 0.97 else 1.38
        ax.text(off * p[0] + (0.12 if f == 0.97 else 0), off * p[1] - (0.12 if f == 0.97 else 0), lab,
                ha="center", va="center", size=9.5, color=c)
    ax.annotate("", (1, 0), (0, 0), arrowprops=dict(arrowstyle="->", color=GRIS))
    ax.text(0.5, 0.08, r"$\cos 2\pi\varphi$", size=9, ha="center", color=GRIS)
    ax.text(-0.08, 0.5, r"$\sin 2\pi\varphi$", size=9, ha="right", color=GRIS, rotation=90)
    ax.annotate("", (0, 1), (0, 0), arrowprops=dict(arrowstyle="->", color=GRIS))
    ax.set_xlim(-1.7, 1.8); ax.set_ylim(-1.6, 1.6)


def fig_rampa(ax):
    pasos = np.arange(0, 12)
    objetivo = np.r_[np.zeros(2), np.full(6, 0.08), np.full(4, -0.03)]
    dq = np.zeros_like(objetivo)
    prev = 0.0
    for k, o in enumerate(objetivo):
        prev = prev + np.clip(o - prev, -0.02, 0.02)
        dq[k] = prev
    ax.step(pasos, objetivo, where="post", color=GRIS, ls="--", lw=1.4, label="objetivo que pide la red")
    ax.step(pasos, dq, where="post", color=ROJO, lw=2, label=r"$\Delta q_t$ aplicada (máx. 0,02 rad/paso)")
    ax.set_xlabel("paso de control (30 ms)", size=9)
    ax.set_ylabel("rad", size=9)
    ax.legend(fontsize=8, frameon=False, loc="lower right")
    ax.tick_params(labelsize=8)
    ax.grid(alpha=0.25)
    for s in ("top", "right"):
        ax.spines[s].set_visible(False)


def fig_castigos(ejes):
    datos = [
        (r"Actitud  $30(\phi^2+\vartheta^2)$", np.linspace(-0.3, 0.3, 200), lambda v: 30 * v ** 2,
         "alabeo o cabeceo (rad)", AZUL),
        (r"Altura  $25(h-0{,}235)^2$", np.linspace(0.12, 0.35, 200), lambda v: 25 * (v - 0.235) ** 2,
         "altura h (m)", VERDE),
        (r"Desvío lateral  $20\,y^2$", np.linspace(-0.2, 0.2, 200), lambda v: 20 * v ** 2,
         "desvío y (m)", NAR),
        (r"Giro  $10\,\psi^2$", np.linspace(-0.4, 0.4, 200), lambda v: 10 * v ** 2,
         "guiñada ψ (rad)", MAG),
    ]
    for ax, (tit, x, f, xl, c) in zip(ejes, datos):
        ax.plot(x, f(x), color=c, lw=2)
        ax.axhline(1, color=ROJO, ls=":", lw=1)
        ax.text(x[0], 1.04, "= premio de estar vivo (+1)", size=7, color=ROJO, va="bottom")
        ax.set_title(tit, size=9.5, color=NAVY, loc="left")
        ax.set_xlabel(xl, size=8)
        ax.set_ylabel("castigo", size=8)
        ax.tick_params(labelsize=7.5)
        ax.grid(alpha=0.25)
        ax.set_ylim(0, max(1.4, f(x).max() * 1.05))
        for s in ("top", "right"):
            ax.spines[s].set_visible(False)
    ejes[1].axvspan(0.12, 0.40, color=VERDE, alpha=0.05)


def fig_terminacion(ax):
    ax.add_patch(Rectangle((-0.6, 0.12), 1.2, 0.28, fc="#eaf5ee", ec=VERDE, lw=1.5))
    ax.text(0, 0.31, "SIGUE EL EPISODIO\n(suma +1 cada paso)", ha="center", va="center", size=9.5,
            color=VERDE)
    ax.axhline(0.235, xmin=0.2, xmax=0.8, color=NAVY, ls="--", lw=1)
    ax.text(-0.55, 0.239, "0,235 m (de pie)", size=8, color=NAVY, va="bottom")
    ax.text(0, 0.06, "cae: se termina", ha="center", size=9, color=ROJO)
    ax.text(0, 0.44, "salta / sale: se termina", ha="center", size=9, color=ROJO)
    ax.text(-0.82, 0.26, "se\ninclina\n> 0,6 rad", ha="center", va="center", size=8.5, color=ROJO)
    ax.text(0.82, 0.26, "se\ninclina\n> 0,6 rad", ha="center", va="center", size=8.5, color=ROJO)
    ax.set_xlim(-1, 1); ax.set_ylim(0, 0.5)
    ax.set_xlabel("alabeo o cabeceo (rad)", size=8.5)
    ax.set_ylabel("altura h (m)", size=8.5)
    ax.tick_params(labelsize=8)
    for s in ("top", "right"):
        ax.spines[s].set_visible(False)


# ================================================================ documento
def construir():
    d = Doc(SALIDA)
    x0, y0, z0, zp0 = directa(QC0, QF0, QT0, 1)
    qc_i, qf_i, qt_i, zp_i, D0 = inversa(x0, y0, z0, 1)

    d.portada("De dónde sale cada ecuación", "Guía de estudio para la sustentación", [
        "Esta guía explica, ecuación por ecuación, las fórmulas de las notas de la sustentación: "
        "cinemática (diapositiva 28), dinámica (29), modelo del servo (30), marchas (31), aprendizaje "
        "por refuerzo y PPO (21 y 34) y la función de recompensa (35).",
        "Cada sección tiene la misma estructura: (1) una figura que muestra qué mide cada símbolo, "
        "(2) la ecuación, (3) de dónde sale paso a paso y (4) un ejemplo con los números reales del "
        "robot, para que puedan responder si el jurado pregunta «¿y eso de dónde sale?».",
        "Los números se calcularon con el mismo código del proyecto: kinematics.py (longitudes medidas "
        "y postura de pie), el modelo nova_sm3_real.xml (masas nominales) y los parámetros de "
        "entrenamiento de las marchas v33/v34.",
        "Contenido:  1. Coordenadas del robot · 2. Cinemática directa · 3. Cinemática inversa · "
        "4. Jacobiano · 5. Dinámica (Lagrange y base flotante) · 6. Modelo del servo · 7. Marchas · "
        "8. Aprendizaje por refuerzo · 9. PPO · 10. Control residual y red · 11. Recompensa · "
        "12. Resumen en una página.",
    ])

    # ---------------------------------------------------------------- 1. coordenadas
    d.seccion = "1. Coordenadas del robot"
    d.nueva()
    d.titulo("1. ¿Con qué números se describe el robot?")
    d.parrafo("Antes de cualquier ecuación hay que decidir qué números describen por completo la "
              "postura del robot. A esos números se les llama coordenadas generalizadas y se juntan "
              "en un vector q.")
    d.ecuacion(r"$\mathbf{q} = [\,\mathbf{r}_B^{T}\ \ \eta_B^{T}\ \ \mathbf{q}_J^{T}\,]^{T} \in \mathbb{R}^{18}$")
    d.simbolos([
        (r"$\mathbf{r}_B$", "Posición (x, y, z) del centro del cuerpo respecto al suelo: 3 números."),
        (r"$\eta_B$", "Orientación del cuerpo: alabeo φ (de lado a lado), cabeceo ϑ (adelante-atrás) y "
                      "guiñada ψ (girar como un trompo): 3 números."),
        (r"$\mathbf{q}_J$", "Los 12 ángulos de los servos: 4 patas × (coxa, fémur, tibia)."),
        (r"$^{T}$", "Transpuesta: solo indica que se escriben como una columna."),
    ])
    d.parrafo("¿Por qué 18 y no 12? Porque el cuerpo no está atornillado al suelo: puede subir, bajar, "
              "inclinarse y girar. Esas 6 coordenadas existen aunque ningún motor las controle "
              "directamente; el cuerpo se mueve solo porque las patas empujan el suelo. Por eso se "
              "dice que el robot es de «base flotante». Un brazo robótico industrial, que está fijo, "
              "solo necesitaría los ángulos de sus articulaciones.")
    d.figura(3.2, fig_base_flotante, ancho=6.2,
             pie="Figura 1. Las 6 coordenadas del cuerpo (r_B, η_B) no tienen motor; los 12 servos (τ) "
                 "y el suelo (λ) son los que lo mueven.")
    d.titulo("Las tres articulaciones de una pata", 2)
    d.vinetas([
        "Coxa (cadera lateral): abre o cierra la pata hacia el costado. Gira alrededor del eje que va "
        "de adelante hacia atrás del cuerpo.",
        "Fémur (muslo): mueve la pata adelante y atrás.",
        "Tibia (rodilla): dobla la pata. Con el fémur, decide la altura y el avance del pie.",
        r"Longitudes medidas en el robot: $l_c$ = 38,1 mm, $l_f$ = 108,0 mm, $l_t$ = 135,9 mm. "
        r"Postura de pie: $q_c$ = 0,10 rad, $q_f$ = 0,42 rad, $q_t$ = −0,84 rad (5,7°, 24,1° y −48,1°).",
        r"$s_i$ = +1 en las patas izquierdas y −1 en las derechas. Así se usa la misma ecuación para las "
        "cuatro patas: las del lado derecho son el espejo de las del izquierdo.",
    ])

    # ---------------------------------------------------------------- 2. directa
    d.seccion = "2. Cinemática directa"
    d.nueva()
    d.titulo("2. Cinemática directa: de los ángulos a la posición del pie")
    d.parrafo("Pregunta que responde: «si pongo los servos en estos ángulos, ¿dónde queda el pie?». Se "
              "resuelve en dos partes: primero se mira la pata de lado (fémur y tibia, figura 2) y "
              "luego de frente, para añadir el giro de la coxa (figura 3).")
    d.figura(4.3, fig_directa, ancho=5.0,
             pie="Figura 2. Vista lateral de la pata en la postura de pie (dibujada a escala).")
    d.titulo("Paso 1: ángulo absoluto de la tibia", 2)
    d.ecuacion(r"$Q = q_f + q_t$")
    d.parrafo(r"El servo de la tibia mide su ángulo respecto al fémur, no respecto a la vertical. Si el "
              r"muslo ya está inclinado $q_f$ y la rodilla dobla $q_t$, la tibia queda inclinada "
              r"$q_f + q_t$ respecto a la vertical (los ángulos se suman en cadena). Ejemplo: "
              r"0,42 + (−0,84) = −0,42 rad: la tibia apunta hacia adelante.")
    d.titulo("Paso 2: posición en el plano de la pata", 2)
    d.ecuacion(r"$x = -l_f\sin q_f - l_t \sin Q \qquad\qquad z_p = -l_f \cos q_f - l_t\cos Q$")
    d.parrafo("De dónde sale: es trigonometría de un triángulo rectángulo aplicada a cada segmento. Un "
              "segmento de largo l inclinado un ángulo θ respecto a la vertical avanza l·sin θ en "
              "horizontal y baja l·cos θ en vertical. El pie está al final de los dos segmentos, así "
              "que se suma lo que aporta el muslo más lo que aporta la tibia.")
    d.vinetas([
        r"Signo menos en $x$: un ángulo positivo del fémur lleva la rodilla hacia atrás (−x).",
        r"Signo menos en $z_p$: el pie está debajo de la cadera, en z negativo.",
        f"Ejemplo en la postura de pie: x = −108·sin(0,42) − 135,9·sin(−0,42) = "
        f"{1000 * x0:+.1f} mm (casi debajo de la cadera); $z_p$ = {1000 * zp0:.1f} mm.",
    ])

    d.nueva()
    d.titulo("Paso 3: el giro de la coxa (vista de frente)", 2)
    d.figura(3.9, lambda ax: fig_coxa(ax, False), ancho=4.6,
             pie="Figura 3. La coxa gira todo el plano de la pata un ángulo a (exagerado para que se vea).")
    d.ecuacion(r"$a = s_i\,q_c \qquad y = \cos a\cdot s_i l_c - \sin a\cdot z_p "
               r"\qquad z = \sin a\cdot s_i l_c + \cos a\cdot z_p$")
    d.parrafo("De dónde sale: es una matriz de rotación en 2D. Si la coxa no girara, el pie estaría en "
              r"el punto $(s_i l_c,\ z_p)$: corrido $l_c$ hacia el costado (el largo de la coxa) y "
              r"$z_p$ hacia abajo. Al girar la coxa un ángulo $a$, todo ese punto rota alrededor de la "
              "cadera, y una rotación en 2D se escribe siempre así:")
    d.matriz([[[r"$y$"], [r"$z$"]], "$=$", [[r"$\cos a$", r"$-\sin a$"], [r"$\sin a$", r"$\cos a$"]],
              [[r"$s_i\,l_c$"], [r"$z_p$"]]], size=15)
    d.parrafo(r"Multiplicando la matriz por el vector salen exactamente las dos fórmulas de y y z. El "
              r"$s_i$ multiplica a $q_c$ y a $l_c$ para que en las patas derechas el giro y el "
              r"corrimiento vayan en sentido contrario (efecto espejo).")
    d.idea(f"Resultado para la pata delantera izquierda de pie: p = (x, y, z) = ({1000 * x0:.1f}, "
           f"{1000 * y0:.1f}, {1000 * z0:.1f}) mm respecto a su cadera. La cinemática solo depende de "
           "la geometría (longitudes y ángulos), que se midió en el robot; por eso sí se pudo validar "
           "con el robot suspendido.")

    # ---------------------------------------------------------------- 3. inversa
    d.seccion = "3. Cinemática inversa"
    d.nueva()
    d.titulo("3. Cinemática inversa: de la posición del pie a los ángulos")
    d.parrafo("Pregunta que responde: «quiero el pie en este punto, ¿qué ángulos mando a los servos?». "
              "Es la que se usó para generar las marchas: se dibuja la trayectoria del pie y la inversa "
              "la convierte en ángulos. Se resuelve deshaciendo los pasos de la directa en orden "
              "contrario: primero la coxa y después el triángulo fémur-tibia.")
    d.figura(3.6, lambda ax: fig_coxa(ax, True), ancho=4.4,
             pie="Figura 4. Vista frontal: la coxa y la pata forman un triángulo rectángulo.")
    d.titulo("Paso 1: quitar la coxa con Pitágoras", 2)
    d.ecuacion(r"$z_p = -\sqrt{y^2 + z^2 - l_c^2}$")
    d.parrafo(r"La coxa y el plano de la pata son perpendiculares (figura 4). La distancia de la cadera "
              r"al pie, $\sqrt{y^2+z^2}$, es la hipotenusa; los catetos son $l_c$ y $|z_p|$. Por "
              r"Pitágoras, $|z_p|^2 = (y^2+z^2) - l_c^2$. El signo menos es porque el pie está abajo.")
    d.titulo("Paso 2: el ángulo de la coxa", 2)
    d.ecuacion(r"$q_c = s_i\,[\,\mathrm{atan2}(z,\,y) - \mathrm{atan2}(z_p,\ s_i\,l_c)\,]$")
    d.parrafo(r"atan2(z, y) es la dirección real del pie vista desde la cadera. atan2($z_p$, $s_i l_c$) es "
              "la dirección que tendría el pie si la coxa estuviera en cero. La diferencia entre las "
              "dos es justamente cuánto giró la coxa. Se usa atan2 y no arctan porque atan2 mira los "
              "signos de los dos números y da el ángulo en el cuadrante correcto (entre −180° y 180°).")

    d.nueva()
    d.titulo("Paso 3: la rodilla con la ley del coseno", 2)
    d.figura(3.7, fig_ley_coseno, ancho=4.0,
             pie="Figura 5. El muslo, la tibia y la línea cadera-pie forman un triángulo.")
    d.ecuacion(r"$r^2 = x^2 + z_p^2 \qquad D = \dfrac{r^2 - l_f^2 - l_t^2}{2\,l_f\,l_t} "
               r"\qquad q_t = -\arccos D$")
    d.parrafo(r"De dónde sale: en el triángulo de la figura 5 se conocen los tres lados: $l_f$, $l_t$ "
              r"y $r$ (distancia cadera-pie, por Pitágoras). La ley del coseno dice "
              r"$r^2 = l_f^2 + l_t^2 - 2l_f l_t\cos\gamma$, donde $\gamma$ es el ángulo interior de la "
              r"rodilla. Como la rodilla doblada un ángulo $|q_t|$ deja un ángulo interior "
              r"$\gamma = \pi - |q_t|$ y $\cos(\pi - |q_t|) = -\cos|q_t|$, al despejar queda "
              r"$\cos|q_t| = D$.")
    d.vinetas([
        r"El arccos da dos soluciones (rodilla hacia adelante o hacia atrás). El signo menos de "
        r"$q_t = -\arccos D$ elige la que dobla como en el robot real.",
        r"Si $|D| > 1$ el pie está fuera de alcance (más lejos que la pata estirada) y el código lo rechaza.",
    ])
    d.titulo("Paso 4: el ángulo del fémur", 2)
    d.ecuacion(r"$q_f = \mathrm{atan2}(b,\,d) - \mathrm{atan2}(l_t\sin q_t,\ l_f + l_t\cos q_t)"
                   r"\qquad b=-x,\ \ d=-z_p$")
    d.parrafo(r"$\alpha$ = atan2(b, d) es el ángulo de la línea cadera-pie respecto a la vertical. Pero "
              r"el muslo no va por esa línea: como la tibia está doblada, el muslo queda corrido un "
              r"ángulo $\beta$. Ese $\beta$ se calcula viendo a la tibia como un vector "
              r"$(l_t\cos q_t,\ l_t\sin q_t)$ pegado al final del muslo: el pie queda en "
              r"$(l_f + l_t\cos q_t,\ l_t\sin q_t)$ medido desde el muslo, y su ángulo es $\beta$. "
              r"Entonces $q_f = \alpha - \beta$.")
    d.idea(f"Comprobación con los números: al meter el pie de la postura de pie en la inversa sale "
           f"D = {D0:.3f}, $q_t$ = {qt_i:.3f} rad, $q_f$ = {qf_i:.3f} rad y $q_c$ = {qc_i:.3f} rad: "
           "exactamente los ángulos de partida. La directa y la inversa son una la deshecha de la otra.",
           titulo="Comprobación")

    # ---------------------------------------------------------------- 4. jacobiano
    d.seccion = "4. Jacobiano"
    d.nueva()
    d.titulo("4. Jacobiano: velocidades y fuerzas")
    d.figura(3.3, fig_jacobiano, ancho=4.4,
             pie="Figura 6. Pata apoyada: los servos giran, el pie se mueve y el suelo empuja (f).")
    d.ecuacion(r"$\dot{\mathbf{p}} = J(\mathbf{q})\,\dot{\mathbf{q}} \qquad\qquad "
               r"J_{ab} = \dfrac{\partial p_a}{\partial q_b}$")
    d.parrafo(r"De dónde sale: se deriva la cinemática directa respecto al tiempo con la regla de la "
              r"cadena. Cada elemento de J dice cuánto se mueve la coordenada a del pie si se mueve un "
              r"poquito la articulación b. Por ejemplo, para la pata vista de lado (fémur y tibia):")
    d.matriz(["$J =$", [[r"$-l_f\cos q_f - l_t\cos Q$", r"$-l_t\cos Q$"],
                         [r"$l_f\sin q_f + l_t\sin Q$", r"$l_t\sin Q$"]]], size=14)
    Jn = jacobiano_planar(QF0, QT0)
    f_pata = M_TOTAL * G / 4
    tau = Jn.T @ np.array([0.0, f_pata])
    d.parrafo(r"Se obtiene derivando $x$ y $z_p$ del paso 2 de la directa (la derivada de sin es cos y "
              r"la de cos es −sin).")
    d.titulo("La misma matriz da las fuerzas", 2)
    d.ecuacion(r"$\tau = J^{T}\,\mathbf{f}$")
    d.parrafo(r"De dónde sale: del principio del trabajo virtual. La potencia que entregan los servos "
              r"($\tau^T\dot{q}$) tiene que ser igual a la potencia que recibe el pie "
              r"($\mathbf{f}^T\dot{\mathbf{p}} = \mathbf{f}^T J\dot{q}$). Como eso vale para cualquier "
              r"velocidad, $\tau = J^T\mathbf{f}$. Es la palanca generalizada: convierte una fuerza en "
              r"el pie en el par que siente cada servo.")
    d.idea(f"Ejemplo con el robot: masa nominal ≈ {M_TOTAL:.2f} kg, así que con 4 patas apoyadas cada pie "
           f"recibe ≈ {f_pata:.1f} N hacia arriba. En la postura de pie, $J^T\\mathbf{{f}}$ da "
           f"$|\\tau_f|$ ≈ {abs(tau[0]):.2f} N·m y $|\\tau_t|$ ≈ {abs(tau[1]):.2f} N·m. La tibia carga "
           "casi todo porque el pie está casi debajo de la cadera (brazo de palanca pequeño para el "
           "fémur). El MG996R da ≈ 1 N·m, así que hay margen.")

    # ---------------------------------------------------------------- 5. dinámica
    d.seccion = "5. Dinámica"
    d.nueva()
    d.titulo("5. Dinámica: de dónde salen las fuerzas")
    d.parrafo("La cinemática solo dice dónde están las piezas. La dinámica añade por qué se mueven: "
              "masas, gravedad, inercia y empujes del suelo. Se usó el método de Lagrange porque no "
              "hace falta dibujar cada fuerza interna entre piezas: basta con escribir dos energías.")
    d.figura(3.8, fig_lagrange, ancho=4.2,
             pie="Figura 7. Cada pieza k tiene masa m_k, su centro de masa a una altura z_k y velocidad v_k.")
    d.titulo("Las dos energías", 2)
    d.ecuacion(r"$K = \frac{1}{2}\sum_k \left(m_k\,\mathbf{v}_k^{T}\mathbf{v}_k + "
               r"\omega_k^{T} I_k\,\omega_k\right) \qquad\qquad U = \sum_k m_k\,g\,z_k$")
    d.simbolos([
        (r"$K$", "Energía cinética (por moverse). Es el ½mv² de física 1, sumada para el cuerpo, las coxas, "
                 "los fémures y las tibias. El segundo término es lo mismo pero para el giro."),
        (r"$I_k$", "Tensor de inercia: qué tanto se resiste la pieza a girar (la «masa» del giro)."),
        (r"$U$", "Energía potencial (por la altura): masa × 9,81 × altura del centro de masa."),
    ])
    d.titulo("La ecuación de Lagrange", 2)
    d.ecuacion(r"$L = K - U \qquad\qquad \dfrac{d}{dt}\left(\dfrac{\partial L}{\partial \dot{q}}\right) "
               r"- \dfrac{\partial L}{\partial q} = Q$")
    d.parrafo("Se aplica una vez por cada coordenada (18 veces). Q son las fuerzas que vienen de afuera: "
              "los pares de los servos y el contacto con el suelo. Intuición: es la versión de F = m·a "
              "para coordenadas que son ángulos. El primer término sale de la energía cinética y da "
              "«masa × aceleración»; el segundo sale de la potencial y da la gravedad.")

    d.nueva()
    d.titulo("Ejemplo: una pata colgando (lo que pasa con el robot suspendido)", 2)
    d.parrafo(r"Con dos eslabones (fémur $m_1$, tibia $m_2$, centros de masa a $c_1$ y $c_2$ de cada "
              r"junta) y la pata colgando como en la figura 7, al hacer las derivadas de Lagrange sale:")
    d.matriz(["$M(q) =$", [[r"$I_1+I_2+m_1c_1^2+m_2(l_f^2+c_2^2+2l_fc_2\cos q_t)$",
                            r"$I_2+m_2(c_2^2+l_fc_2\cos q_t)$"],
                           [r"$I_2+m_2(c_2^2+l_fc_2\cos q_t)$", r"$I_2+m_2c_2^2$"]]], size=12)
    d.matriz(["$g(q) =$", [[r"$m_1 g c_1 \sin q_f + m_2 g\,(l_f\sin q_f + c_2\sin Q)$"],
                           [r"$m_2\,g\,c_2\sin Q$"]]], size=13)
    m1, m2 = M_FEMUR, M_TIBIA + M_PIE
    c1, c2 = LF / 2, LT / 2
    Q0 = QF0 + QT0
    g1 = m1 * G * c1 * sin(QF0) + m2 * G * (LF * sin(QF0) + c2 * sin(Q0))
    g2 = m2 * G * c2 * sin(Q0)
    d.vinetas([
        r"M depende de $q_t$ (el $\cos q_t$): mover el muslo con la pata estirada cuesta más que con la "
        r"pata recogida, porque la masa queda más lejos del eje. Por eso se escribe $M(q)$.",
        r"M es simétrica: el elemento (1,2) es igual al (2,1). Sale así porque $M_{ab} = "
        r"\partial^2 K/\partial\dot{q}_a\partial\dot{q}_b$ y el orden de derivar no importa.",
        r"g(q) sale de derivar U: $g_a = \partial U/\partial q_a$. Cada término es «peso × brazo de "
        r"palanca horizontal» (el seno es la distancia horizontal al eje).",
        f"Con las masas nominales (fémur {m1:.2f} kg; tibia + pie {m2:.2f} kg; centros a mitad de "
        f"cada eslabón), en la postura de pie: $g_1$ = {g1:.3f} N·m y $g_2$ = {g2:.3f} N·m. Son "
        "pares pequeños: colgada, la pata casi está balanceada.",
    ])
    d.titulo("Coriolis y centrífugas", 2)
    d.matriz([r"$C(q,\dot{q})\,\dot{q} =$", [[r"$-m_2 l_f c_2\sin q_t\,(2\dot{q}_f\dot{q}_t + \dot{q}_t^2)$"],
                                            [r"$m_2 l_f c_2 \sin q_t\,\dot{q}_f^2$"]]], size=13)
    d.parrafo(r"Salen del término $\frac{d}{dt}(\partial L/\partial\dot{q})$: como M cambia con la postura, "
              r"al derivarla en el tiempo aparecen productos de velocidades. $\dot{q}_f^2$ es la fuerza "
              r"centrífuga (la tibia «sale disparada» si el muslo gira rápido) y $\dot{q}_f\dot{q}_t$ es "
              r"Coriolis (cuando dos juntas se mueven a la vez). Si todo está quieto, valen cero: esa es "
              r"una de las comprobaciones de las notas.")

    d.nueva()
    d.titulo("La ecuación completa del robot (base flotante)", 2)
    d.ecuacion(r"$M(\mathbf{q})\,\ddot{\mathbf{q}} + C(\mathbf{q},\dot{\mathbf{q}})\,\dot{\mathbf{q}} + "
               r"\mathbf{g}(\mathbf{q}) + \tau_f = S^{T}\tau + J_c^{T}\lambda$", size=16)
    d.parrafo("Es lo mismo del ejemplo, pero con las 18 coordenadas y las 4 patas. Se lee como un balance: "
              "lo de la izquierda es lo que hay que vencer y lo de la derecha es lo que empuja.")
    d.simbolos([
        (r"$M\ddot{q}$", "Inercia (18×18). Es «masa × aceleración»: lo que cuesta acelerar el robot."),
        (r"$C\dot{q}$", "Coriolis y centrífugas: aparecen cuando varias juntas se mueven a la vez."),
        (r"$g(q)$", "Gravedad: el par necesario para sostener el peso en esa postura."),
        (r"$\tau_f$", "Fricción en las articulaciones: siempre se opone al movimiento."),
        (r"$S^{T}\tau$", "Pares de los 12 servos. S es una matriz de ceros y unos (12×18) que pone cada par "
                         "en su articulación y deja en cero las 6 coordenadas del cuerpo, que no tienen motor."),
        (r"$J_c^{T}\lambda$", "Fuerzas del suelo sobre los pies (λ), convertidas en pares con el Jacobiano "
                              "de contacto: es el mismo $\tau = J^T\mathbf{f}$ de la sección 4."),
    ])
    d.idea("¿Por qué S? Porque es la única forma de que el cuerpo se mueva: los servos no pueden empujar "
           "directamente las 6 coordenadas del cuerpo; solo pueden empujar el suelo, y el suelo, con λ, "
           "empuja al cuerpo. Sin contacto (robot suspendido) λ = 0 y el cuerpo no avanza aunque las "
           "patas se muevan.", titulo="Pregunta típica del jurado")
    d.titulo("Dinámica inversa de una pata", 2)
    d.ecuacion(r"$\tau_i = M_i\,\ddot{q}_i + c_i + g_i + \tau_{f,i} - J_i^{T}\mathbf{f}_i$")
    d.parrafo("Es la misma ecuación despejando el par: dado un movimiento deseado (posición, velocidad y aceleración), ¿cuánto par "
              "necesita cada servo? Se resta $J^T\mathbf{f}$ porque cuando la pata está apoyada el suelo ayuda a "
              "sostener; cuando está en el aire f = 0 y el servo hace todo.")
    d.titulo("Comprobaciones de que el modelo es físicamente correcto", 2)
    d.vinetas([
        r"$M_i = M_i^{T} > 0$: simétrica y definida positiva. Sus autovalores (0,0023; 0,0076 y "
        r"0,0091 kg·m², calculados en MuJoCo) son todos positivos, así que $K = \frac{1}{2}\dot{q}^T M\dot{q}$ "
        "nunca es negativa: no existe una energía de movimiento negativa.",
        r"$C(q, 0) = 0$: si nada se mueve no hay Coriolis (todos sus términos llevan $\dot{q}$).",
        "Es un modelo nominal: las masas son de referencia (no pesadas pieza por pieza). Se usó para "
        "simular y entrenar; validarlo exige el robot apoyado en el suelo (trabajo futuro).",
    ])

    # ---------------------------------------------------------------- 6. actuador
    d.seccion = "6. Modelo del servo"
    d.nueva()
    d.titulo("6. Modelo del servo: por qué la política funciona en el robot")
    d.parrafo("En el simulador un servo ideal llegaría exacto e inmediato al ángulo pedido. El MG996R real "
              "no: se mide en el robot y se reproduce con cuatro efectos en cadena. La figura 8 muestra "
              "qué hace cada uno con una señal de ejemplo.")

    def act(ejes):
        fig_actuador(ejes)
    # 2×2 manual
    alto = 4.0
    d.hay(alto + 0.4)
    ejes = []
    for r in range(2):
        for c in range(2):
            ejes.append(d.fig.add_axes([(MX + 0.35 + c * 3.5) / W, (d.y - (r + 1) * alto / 2 + 0.45) / H,
                                        2.95 / W, (alto / 2 - 0.75) / H]))
    act(ejes)
    d.y -= alto
    d.fig.text(0.5, d.y / H, "Figura 8. Los cuatro efectos del servo, uno por uno (señal de ejemplo).",
               size=9, color=GRIS, ha="center", style="italic")
    d.y -= 0.3
    d.ecuacion(r"$q^{ord}_t = \mathrm{clip}\left(q^{nom}_t + \Delta q_t,\ \ q^{ord}_{t-1} \pm 3°\right)$",
               etiqueta="(1)")
    d.parrafo("clip(valor, mín, máx) recorta el valor para que no salga del intervalo. La orden puede "
              "cambiar como mucho 3° respecto a la anterior: protege los servos de saltos bruscos.")
    d.ecuacion(r"$q^{ef}_j = q^{*}_j + g_j\,(q^{ord}_j - q^{*}_j)$", etiqueta="(2)")
    d.parrafo(r"Es una recta que pasa por la postura de pie $q^*$: si $g_j$ = 0,85, el servo solo hace el 85 % "
              r"del recorrido pedido desde $q^*$. Se mide en el robot comparando el ángulo pedido con el "
              r"que leen los encoders; por eso cada articulación tiene su propio $g_j$.")
    d.ecuacion(r"$|q^{ef}_t - q^{ef}_{t-1}| < 0{,}42° \ \Rightarrow\ q^{ef}_t = q^{ef}_{t-1}$",
               etiqueta="(3)")
    d.parrafo("Zona muerta: el servo tiene una banda en la que no reacciona (engranajes con juego y control "
              "interno). Cambios más pequeños que eso no lo mueven.")
    d.ecuacion(r"$u_t = q^{ef}_{t-d},\qquad d \in \{1,\dots,4\}\ \ (30\ \mathrm{a}\ 120\ \mathrm{ms})$",
               etiqueta="(4)")
    d.parrafo("Retardo: el servo ejecuta la orden de hace d pasos. Se midió ≈ 100 ms (≈ 3 pasos de 30 ms).")
    d.ecuacion(r"$g_j \leftarrow g_j\cdot\mathcal{U}(0{,}95;\ 1{,}05) \qquad "
               r"\mathrm{sesgo} \sim \mathcal{U}(-1°;\ 1°)$", etiqueta="aleatorización")
    d.parrafo(r"$\mathcal{U}(a; b)$ es un número al azar uniforme entre a y b. En cada episodio la ganancia "
              "cambia ±5 % y se suma un error de calibración de hasta 1°: así la red no se aprende un "
              "único servo perfecto y aguanta las diferencias del robot real.")

    # ---------------------------------------------------------------- 7. marchas
    d.seccion = "7. Marchas"
    d.nueva()
    d.titulo("7. Marchas: fase, desfase y factor de apoyo")
    d.ecuacion(r"$\varphi_i = \left(\dfrac{t}{T} + \delta_i\right)\ \mathrm{mod}\ 1$")
    d.simbolos([
        (r"$\varphi_i$", "Fase de la pata i: en qué parte de su ciclo va (0 = empieza, 0,5 = mitad, 1 = vuelve a 0)."),
        (r"$t/T$", "Cuántos ciclos han pasado: tiempo dividido por la duración del ciclo T."),
        (r"$\delta_i$", "Desfase de esa pata. Es lo ÚNICO que cambia entre marchas: todas las patas hacen la "
                        "misma trayectoria, pero corridas en el tiempo."),
        (r"mod 1", "Quedarse con la parte decimal (2,3 → 0,3): el ciclo se repite."),
        (r"$\beta$", "Factor de apoyo: si φ < β la pata está apoyada; si no, está en el aire."),
    ])
    alto = 4.3
    d.hay(alto + 0.4)
    ejes = []
    for r in range(2):
        for c in range(2):
            ejes.append(d.fig.add_axes([(MX + 0.45 + c * 3.5) / W, (d.y - (r + 1) * alto / 2 + 0.45) / H,
                                        2.9 / W, (alto / 2 - 0.8) / H]))
    fig_apoyos(ejes)
    d.y -= alto
    d.fig.text(0.5, d.y / H, "Figura 9. Diagrama de apoyos (azul = apoyada, blanco = en el aire), dos ciclos.",
               size=9, color=GRIS, ha="center", style="italic")
    d.y -= 0.32
    d.vinetas([
        "Gateo: desfases separados ¼ de ciclo y β = 0,75: cada pata pasa ¼ del ciclo en el aire y "
        "nunca hay dos levantadas a la vez → siempre 3 apoyadas (estabilidad estática).",
        "Trote: FL y RR con δ = 0, FR y RL con δ = 0,5 → se mueven las diagonales.",
        "Pace: FL y RL con δ = 0, FR y RR con δ = 0,5 → se mueven las del mismo lado.",
        "Galope: traseras (0 y 0,1) y medio ciclo después las delanteras (0,5 y 0,6); β = 0,4.",
    ], size=10)

    d.nueva()
    d.titulo("La trayectoria de cada pata", 2)
    d.figura(3.4, fig_trayectoria, ancho=6.2, datos=True,
             pie="Figura 10. Un ciclo del trote (β = 0,5; amplitudes 12°/12°).")
    d.ecuacion(r"Apoyo $(\varphi<\beta)$:  $o = a\left(1 - \dfrac{2\varphi}{\beta}\right),\quad \ell = 0$")
    d.ecuacion(r"Vuelo:  $\tau = \dfrac{\varphi-\beta}{1-\beta},\quad o = a\,(-\cos\pi\tau),\quad "
               r"\ell = a_t\sin\pi\tau$")
    d.ecuacion(r"$q_f = q_f^{*} - o(\varphi) \qquad\qquad q_t = q_t^{*} - \ell(\varphi)$")
    d.vinetas([
        r"En apoyo, $o$ baja en línea recta de $+a$ a $-a$: el pie va hacia atrás a velocidad constante y "
        "empuja el cuerpo hacia adelante (como al caminar en una banda).",
        r"En vuelo, $\tau$ va de 0 a 1. $-\cos\pi\tau$ va de −1 a +1 con arranque y llegada suaves "
        r"(velocidad cero en los extremos, sin golpes). $\sin\pi\tau$ vale 0 al despegar y al aterrizar y "
        "es máximo a la mitad: la tibia se dobla para levantar el pie y lo vuelve a apoyar.",
        r"$q^*$ es la postura de pie; la marcha son pequeñas oscilaciones alrededor de ella.",
        "Valores usados: gateo T = 2,6 s (15°/10°); trote T = 1,0 s (12°/12°); pace T = 0,45 s "
        "(12°/12°); galope T = 0,8 s (18°/7°).",
    ])

    # ---------------------------------------------------------------- 8. RL
    d.seccion = "8. Aprendizaje por refuerzo"
    d.nueva()
    d.titulo("8. Aprendizaje por refuerzo (proceso de decisión de Markov)")
    d.figura(2.5, fig_bucle_rl, ancho=6.0,
             pie="Figura 11. El bucle de aprendizaje: observar, actuar, recibir recompensa.")
    d.parrafo(r"El problema se plantea como un proceso de decisión de Markov: en cada paso el agente ve el "
              r"estado $s_t$, elige una acción $a_t$, el entorno pasa a $s_{t+1}$ y entrega una recompensa "
              r"$r_{t+1}$. «Markov» quiere decir que el estado actual tiene toda la información necesaria "
              "para decidir; por eso en el estado se incluye la fase de la marcha y la corrección anterior.")
    d.ecuacion(r"$G_t = \sum_{k=0}^{\infty} \gamma^k\, r_{t+k+1} = r_{t+1} + \gamma\, r_{t+2} + "
               r"\gamma^2 r_{t+3} + \dots$")
    d.parrafo(r"$G_t$ es el retorno: todo lo que se va a ganar de aquí en adelante. El agente no busca la "
              r"mejor recompensa inmediata sino el mejor $G_t$. Con $\gamma$ = 0,99 cada paso futuro vale "
              r"un 1 % menos que el anterior (figura 12).")
    d.figura(2.6, fig_descuento, ancho=5.6, datos=True, pie="Figura 12. Peso que recibe una recompensa según lo lejos que esté.")
    d.vinetas([
        r"¿Por qué descontar? Sin $\gamma$ la suma de un episodio infinito sería infinita, y además lo "
        "cercano es más seguro que lo lejano.",
        r"El agente «mira» unos $1/(1-\gamma)$ = 100 pasos = 3 s hacia adelante: suficiente para ver las "
        "consecuencias de un paso de marcha (un ciclo de trote dura 1 s).",
        r"Actor $\pi_\theta(a|s)$: la política, la probabilidad de cada acción dado el estado (θ = pesos). "
        r"Crítico $V_\phi(s)$: estimación de $G_t$ desde el estado s (φ = pesos).",
    ])

    # ---------------------------------------------------------------- 9. PPO
    d.seccion = "9. PPO"
    d.nueva()
    d.titulo("9. PPO: cómo se actualiza la red sin romperla")
    d.titulo("Paso 1: la ventaja (¿la acción fue mejor de lo esperado?)", 2)
    d.ecuacion(r"$\delta_t = r_t + \gamma\,V(s_{t+1}) - V(s_t) \qquad\qquad "
               r"\hat{A}_t = \sum_{l=0}^{\infty} (\gamma\lambda)^l\,\delta_{t+l}$")
    d.parrafo(r"$\delta_t$ compara lo que pasó ($r_t + \gamma V(s_{t+1})$: lo que gané más lo que espero "
              r"desde donde quedé) con lo que el crítico esperaba antes ($V(s_t)$). Si es positivo, la "
              r"acción fue mejor de lo esperado. $\hat{A}_t$ (GAE) promedia varios $\delta$ futuros con "
              r"peso $(\gamma\lambda)^l$; λ = 0,95 equilibra entre fiarse del crítico (λ pequeño) y fiarse "
              r"de lo que realmente pasó (λ grande).")
    d.titulo("Paso 2: el cociente de probabilidades", 2)
    d.ecuacion(r"$\rho_t(\theta) = \dfrac{\pi_{\theta}(a_t|s_t)}{\pi_{\theta_{vieja}}(a_t|s_t)}$")
    d.parrafo(r"Mide cuánto cambió la red: $\rho$ = 1 es igual que antes; $\rho$ = 1,3 significa que ahora "
              "esa acción es un 30 % más probable.")
    d.titulo("Paso 3: la función objetivo recortada", 2)
    d.ecuacion(r"$L^{CLIP}(\theta) = \mathbb{E}_t\left[\min\left(\rho_t\hat{A}_t,\ "
               r"\mathrm{clip}(\rho_t,\,1-\epsilon,\,1+\epsilon)\,\hat{A}_t\right)\right],\quad \epsilon=0{,}2$")
    d.figura(2.9, fig_clip, n=2, datos=True,
             pie="Figura 13. L^CLIP (rojo): fuera de la franja verde deja de crecer, así que no hay incentivo "
                 "para cambiar más.")
    d.vinetas([
        r"Si $\hat{A}>0$, conviene subir $\rho$ (hacer la acción más probable), pero solo hasta 1,2: más allá "
        "la ganancia queda plana y el gradiente vale cero.",
        r"Si $\hat{A}<0$, conviene bajar $\rho$, pero solo hasta 0,8.",
        r"El min elige siempre el valor más pesimista: la red nunca se premia por un cambio grande. Por eso "
        "PPO es estable: cada actualización mueve la política como mucho un ~20 %.",
        r"$\mathbb{E}_t$ = promedio sobre los pasos recogidos (lotes de 256 muestras, tasa de aprendizaje 0,0003).",
    ], size=10)

    # ---------------------------------------------------------------- 10. residual y red
    d.seccion = "10. Control residual y red"
    d.nueva()
    d.titulo("10. Control residual: qué ve la red y qué devuelve")
    d.ecuacion(r"$\mathbf{q}_t = \mathbf{q}^{nom}_t + \Delta\mathbf{q}_t, \qquad |\Delta q| \leq 0{,}08\ "
               r"\mathrm{rad}\ (\approx 4{,}6°)$")
    d.parrafo("La red no inventa la marcha: la marcha nominal de la sección 7 ya camina y la red solo le suma "
              "una corrección pequeña. Si la red se equivoca, el error está acotado a 4,6°.")
    d.titulo("La observación (22 números)", 2)
    d.ecuacion(r"$s_t = [\ \tilde{q}_t - q^{*},\ \ \sin 2\pi\varphi_t,\ \ \cos 2\pi\varphi_t,\ \ "
               r"\Delta q_{t-1}/0{,}08\ ] \in \mathbb{R}^{22}$")
    d.figura(2.2, fig_fase_circulo, ancho=2.6,
             pie="Figura 14. La fase como punto en un círculo: 0,97 queda pegado a 0.")
    d.vinetas([
        r"$\tilde{q}_t - q^*$ (8): ángulos medidos, con ruido, de fémures y tibias, menos la postura de pie.",
        r"$\sin 2\pi\varphi$, $\cos 2\pi\varphi$ (2): si se diera φ directo, 0,97 y 0,0 parecerían muy "
        "distintos aunque están juntos en el ciclo. En el círculo quedan pegados.",
        r"$\Delta q_{t-1}/0{,}08$ (12): la corrección anterior, normalizada a [−1, 1]. 8 + 2 + 12 = 22.",
    ], size=10)
    d.titulo("La acción y el límite de cambio", 2)
    d.ecuacion(r"$\mathrm{obj} = 0{,}08\cdot\mathrm{clip}(a_t\odot m,\,-1,\,1) \qquad "
               r"\Delta q_t = \Delta q_{t-1} + \mathrm{clip}(\mathrm{obj} - \Delta q_{t-1},\ \pm 0{,}02)$")
    d.figura(2.3, fig_rampa, ancho=5.4, datos=True,
             pie="Figura 15. Aunque la red pida un salto, la corrección sube como mucho 0,02 rad por paso.")
    d.parrafo(r"$\odot$ es multiplicar elemento a elemento y $m$ es una máscara: 0 en las coxas y 1 en "
              "fémures y tibias, así que solo se corrigen 8 articulaciones.")

    d.nueva()
    d.titulo("La red neuronal (actor-crítico)", 2)
    d.figura(3.0, fig_red, ancho=6.2,
             pie="Figura 16. Perceptrón de 2 capas de 64 neuronas (se dibujan solo algunas).")
    d.ecuacion(r"$h_1 = \tanh(W_1 s + b_1) \qquad h_2 = \tanh(W_2 h_1 + b_2) \qquad \mu = W_3 h_2 + b_3$")
    d.figura(2.0, fig_tanh, ancho=3.4, datos=True)
    d.vinetas([
        r"$W_1$ es una matriz 64×22: cada neurona hace una suma ponderada de los 22 datos más un sesgo $b$.",
        r"tanh comprime la suma a (−1, 1). Sin ella, tres capas seguidas serían una sola multiplicación de "
        "matrices (todo lineal) y la red no podría aprender relaciones curvas.",
        r"$\mu$ son las 12 acciones medias. Al entrenar se suma ruido gaussiano $a \sim \mathcal{N}(\mu, "
        r"\sigma^2)$ para explorar; en el robot se usa solo $\mu$.",
        "El crítico tiene la misma forma, pero con una sola salida: V(s).",
        "Parámetros del actor: 22·64 + 64 + 64·64 + 64 + 64·12 + 12 = 6 476 números.",
    ])

    # ---------------------------------------------------------------- 11. recompensa
    d.seccion = "11. Función de recompensa"
    d.nueva()
    d.titulo("11. La función de recompensa, término por término")
    d.ecuacion(r"$r_t = 1 + w_{av}\Delta x - w_{act}(\phi^2+\vartheta^2) - 25(h-0{,}235)^2 - "
               r"0{,}25\|e_q\|^2 - 0{,}04\|\Delta q\|^2$", size=13.5)
    d.ecuacion(r"$-\ w_{lat}\,y^2 - w_{giro}\,\psi^2 - w_{suav}\sum_j\left(\dfrac{\Delta q_{t,j}-"
               r"\Delta q_{t-1,j}}{0{,}02}\right)^2 - w_{cox}\,\bar{e}^2_{coxa}$", size=13.5)
    d.parrafo("La recompensa es la única forma de decirle a la red qué es «caminar bien». Tiene un premio "
              "por sobrevivir, un premio por avanzar y castigos por cada cosa que no queremos.")
    alto = 4.2
    d.hay(alto + 0.4)
    ejes = []
    for r in range(2):
        for c in range(2):
            ejes.append(d.fig.add_axes([(MX + 0.45 + c * 3.5) / W, (d.y - (r + 1) * alto / 2 + 0.45) / H,
                                        2.9 / W, (alto / 2 - 0.8) / H]))
    fig_castigos(ejes)
    d.y -= alto
    d.fig.text(0.5, d.y / H, "Figura 17. Los castigos cuadráticos: pequeños cerca de cero y crecen rápido.",
               size=9, color=GRIS, ha="center", style="italic")
    d.y -= 0.32
    d.idea("¿Por qué al cuadrado? Por dos razones: (1) no importa el signo (inclinarse a la izquierda o a "
           "la derecha es igual de malo) y (2) un error pequeño casi no castiga, pero uno grande castiga "
           "mucho: 0,1 rad de alabeo cuesta 30·0,01 = 0,3, pero 0,3 rad cuesta 2,7, más que el +1 de "
           "seguir vivo.")

    d.nueva()
    d.simbolos([
        (r"$1$", "Premio por cada paso de 30 ms que el robot sigue en pie. Si cae, el episodio termina y "
                 "deja de sumar: caer es lo peor que puede pasar."),
        (r"$w_{av}\Delta x$", "Avance hacia adelante en ese paso (m). Ejemplo: el pace avanza ≈ 3,66 m en "
                              "20 s → 5,5 mm por paso → 10·0,0055 = 0,055 por paso."),
        (r"$w_{act}(\phi^2+\vartheta^2)$", "Inclinación: alabeo φ y cabeceo ϑ en radianes (w = 30)."),
        (r"$25(h-0{,}235)^2$", "Altura del cuerpo distinta de la de pie (0,235 m): no agacharse ni saltar."),
        (r"$0{,}25\|e_q\|^2$", "Error entre ángulos pedidos y reales: que los servos alcancen la orden. "
                               r"$\|v\|^2$ es la suma de los cuadrados de los componentes."),
        (r"$0{,}04\|\Delta q\|^2$", "Tamaño de la corrección: la red prefiere corregir poco."),
        (r"$w_{lat}\,y^2$", "Desvío lateral y respecto a la línea recta de partida (w = 20 a 30)."),
        (r"$w_{giro}\,\psi^2$", "Guiñada ψ: girar sobre sí mismo en vez de ir recto (w = 10)."),
        (r"$w_{suav}\Sigma(\cdot)^2$", "Brusquedad: cuánto cambia la corrección de un paso al otro, "
                                       "dividido por el máximo permitido (0,02). w = 0,3."),
        (r"$w_{cox}\,\bar{e}^2_{coxa}$", "Que las coxas no se aparten de su posición (w = 1; 0,1 en el pace)."),
        (r"$w_{gc}(\Delta\psi_{ciclo})^2$", "Al cerrar cada ciclo: el giro acumulado en todo el ciclo (w = 5). "
                                            "Atrapa giros lentos que paso a paso casi no se notan."),
    ], col=1.85)
    d.titulo("¿Cuándo termina un episodio?", 2)
    d.figura(2.6, fig_terminacion, ancho=4.8, datos=True,
             pie="Figura 18. El episodio sigue mientras la altura esté entre 0,12 y 0,40 m y la inclinación sea < 0,6 rad (34°).")
    d.titulo("Pesos por marcha", 2)
    tabla = [("", "Gateo", "Trote", "Galope", "Pace"),
             ("avance w_av", "40", "10", "30", "10"),
             ("actitud w_act", "30", "30", "30", "30"),
             ("lateral w_lat", "20", "20", "30", "20"),
             ("giro w_giro / w_gc", "10 / 5", "10 / 5", "10 / 5", "10 / 5"),
             ("suavidad w_suav", "0,3", "0,3", "0,3", "0,3"),
             ("coxas w_cox", "1", "1", "1", "0,1")]
    xs = [MX + 0.2, MX + 2.6, MX + 3.6, MX + 4.6, MX + 5.6]
    for k, fila in enumerate(tabla):
        d.hay(0.24)
        for j, c in enumerate(fila):
            d.fig.text((xs[j] + (0.4 if j else 0)) / W, d.y / H, c, size=10, va="top",
                       ha="center" if j else "left", color=NAVY if k == 0 else TINTA,
                       weight="bold" if k == 0 else "normal")
        d.y -= 0.24
    d.y -= 0.1
    d.parrafo("Lectura de la tabla: el gateo es lento, así que se le premia más el avance (40) para que no "
              "se quede quieto; el galope es el que más se desvía, así que se castiga más el desvío lateral "
              "(30). En el pace se aflojó el castigo de las coxas (0,1) porque es una marcha lateral que "
              "necesita balancear el cuerpo de lado a lado.", size=10)

    # ---------------------------------------------------------------- 12. resumen
    d.seccion = "12. Resumen"
    d.nueva()
    d.titulo("12. Resumen en una página (para repasar antes de entrar)")
    filas = [
        ("Directa", r"$x=-l_f\sin q_f-l_t\sin Q$", "Trigonometría de cada eslabón, sumada en cadena."),
        ("", r"$[y\ z]^T = R(a)\,[s_il_c\ \ z_p]^T$", "Rotación 2D por el giro de la coxa."),
        ("Inversa", r"$z_p=-\sqrt{y^2+z^2-l_c^2}$", "Pitágoras: la coxa es perpendicular a la pata."),
        ("", r"$q_t=-\arccos D$", "Ley del coseno en el triángulo muslo-tibia-línea al pie."),
        ("", r"$q_f=\alpha-\beta$", "Ángulo hacia el pie menos lo que corre la tibia doblada."),
        ("Jacobiano", r"$\dot{p}=J\dot{q},\ \ \tau=J^Tf$", "Derivar la directa; trabajo virtual."),
        ("Lagrange", r"$\frac{d}{dt}\frac{\partial L}{\partial\dot{q}}-\frac{\partial L}{\partial q}=Q$",
         "F = m·a para ángulos, a partir de K y U."),
        ("Base flot.", r"$M\ddot{q}+C\dot{q}+g+\tau_f=S^T\tau+J_c^T\lambda$",
         "Inercia + Coriolis + gravedad + fricción = servos + suelo."),
        ("Servo", r"$q^{ef}=q^*+g_j(q^{ord}-q^*)$", "Ganancia, + límite 3°, zona muerta y retardo."),
        ("Marchas", r"$\varphi_i=(t/T+\delta_i)\ \mathrm{mod}\ 1$", "Misma trayectoria, distinto desfase."),
        ("Retorno", r"$G_t=\sum\gamma^k r_{t+k+1}$", "Lo que se ganará; γ = 0,99 → mira 3 s."),
        ("Ventaja", r"$\delta_t=r_t+\gamma V(s')-V(s)$", "¿Mejor o peor de lo esperado?"),
        ("PPO", r"$\min(\rho\hat{A},\ \mathrm{clip}(\rho,0{,}8,1{,}2)\hat{A})$", "Cambios de máx. 20 %."),
        ("Residual", r"$q=q^{nom}+\Delta q,\ |\Delta q|\leq0{,}08$", "La red solo corrige; ±0,02 rad/paso."),
        ("Recompensa", r"$r=1+w\Delta x-\sum w_ic_i$", "Vivir + avanzar − castigos cuadráticos."),
    ]
    for a, b, c in filas:
        d.hay(0.42)
        d.fig.text((MX + 0.05) / W, d.y / H, a, size=10, color=AZUL, weight="bold", va="top")
        d.fig.text((MX + 1.2) / W, d.y / H, b, size=12, color=NAVY, va="top")
        d.fig.text((MX + 4.55) / W, d.y / H, c, size=9.3, color=TINTA, va="top", wrap=True)
        d.y -= 0.46
        d.fig.add_artist(plt.Line2D([MX / W, 1 - MX / W], [(d.y + 0.06) / H] * 2,
                                    transform=d.fig.transFigure, color="#dde3ec", lw=0.6))
    d.y -= 0.1
    d.idea("Si preguntan «¿por qué no validaron la dinámica?»: la cinemática depende solo de la geometría, "
           "que se midió. La dinámica depende de masas y fuerzas de contacto (λ), que solo existen con el "
           "robot apoyado; suspendido λ = 0. Se usó para simular y entrenar, y su validación física es "
           "trabajo futuro.", titulo="Pregunta probable")
    d.cerrar()
    print("PDF:", SALIDA, "páginas:", d.n)


if __name__ == "__main__":
    construir()
