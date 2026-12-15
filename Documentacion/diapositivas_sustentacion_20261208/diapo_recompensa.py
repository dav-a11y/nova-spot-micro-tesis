"""Diapositiva 16:9 con la recompensa del PPO y el significado de cada variable."""
import sys
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
from matplotlib.patches import FancyBboxPatch, Circle

plt.rcParams["mathtext.fontset"] = "stix"
plt.rcParams["font.family"] = "STIXGeneral"

AZUL = "#0B2265"
ROJO = "#B5222B"
FONDO_P = "#ECEFF8"
FONDO_C = "#FAF3E3"
TXT = "#1E1E1E"

fig = plt.figure(figsize=(16, 9), dpi=150)
ax = fig.add_axes([0, 0, 1, 1])
ax.set_xlim(0, 160)
ax.set_ylim(0, 90)
ax.axis("off")
fig.patch.set_facecolor("white")

# Título
ax.text(5, 84, "Recompensa del entrenamiento PPO", fontsize=34, weight="bold", color=AZUL, va="center")
ax.plot([5, 155], [79.5, 79.5], color="#C9A227", lw=3)

# Ecuación
ax.add_patch(FancyBboxPatch((5, 60), 150, 17, boxstyle="round,pad=0,rounding_size=1.5", fc=AZUL, ec="none"))
ec1 = (r"$r_t = 1 + w_{av}\,\Delta x - w_{act}\,(\varphi^2+\vartheta^2) - 25\,(h-0{,}235)^2"
       r" - 0{,}25\,\|e_q\|^2 - 0{,}04\,\|\Delta q\|^2$")
ec2 = (r"$-\, w_{lat}\,y^2 - w_{giro}\,\psi^2 - w_{suav}\sum_j\left(\frac{\Delta q_{t,j}-\Delta q_{t-1,j}}{0{,}02}\right)^2"
       r" - w_{cox}\,\bar{e}^{\,2}_{coxa}$")
ec3 = r"al completar cada ciclo:  $-\,w_{gc}\,(\Delta\psi_{ciclo})^2$"
ax.text(80, 73.6, ec1, fontsize=23, color="white", ha="center", va="center")
ax.text(80, 67.4, ec2, fontsize=23, color="white", ha="center", va="center")
ax.text(80, 62.4, ec3, fontsize=17, color="#DDE3F3", ha="center", va="center")

# Tarjetas
ax.add_patch(FancyBboxPatch((5, 6), 44, 50, boxstyle="round,pad=0,rounding_size=2", fc=FONDO_P, ec="none"))
ax.add_patch(FancyBboxPatch((52, 6), 103, 50, boxstyle="round,pad=0,rounding_size=2", fc=FONDO_C, ec="none"))

# Iconos
ax.add_patch(Circle((11, 50), 3.3, fc=AZUL, ec="none"))
ax.plot([9.3, 10.6, 12.9], [50.1, 48.6, 51.6], color="white", lw=4, solid_capstyle="round")
ax.text(16, 50, "Premia", fontsize=26, weight="bold", color=AZUL, va="center")
ax.add_patch(Circle((58, 50), 3.3, fc=ROJO, ec="none"))
ax.add_patch(Circle((58, 50), 2.0, fc="none", ec="white", lw=3.5))
ax.plot([56.6, 59.4], [51.4, 48.6], color="white", lw=3.5)
ax.text(63, 50, "Castiga", fontsize=26, weight="bold", color=ROJO, va="center")


def item(x, y, simbolo, texto, color, ancho_sim=11, tam=19):
    ax.text(x, y, simbolo, fontsize=tam, color=color, va="center")
    ax.text(x + ancho_sim, y, texto, fontsize=16, color=TXT, va="center")


premia = [
    (r"$1$", "por cada paso de 30 ms\nque el robot sigue de pie"),
    (r"$\Delta x$", "avance hacia adelante\nen el paso (m)"),
    (r"$w_{av}$", "peso del avance"),
]
y = 41
for s, t in premia:
    item(8, y, s, t, AZUL, 8)
    y -= 10

castiga_izq = [
    (r"$\varphi,\ \vartheta$", "alabeo y cabeceo del cuerpo (rad)"),
    (r"$h$", "altura del cuerpo; de pie, 0,235 m"),
    (r"$e_q$", "diferencia entre los ángulos y la\nmarcha nominal (rad)"),
    (r"$\Delta q$", "corrección que suma la política (rad)"),
    (r"$y$", "desvío lateral acumulado (m)"),
]
castiga_der = [
    (r"$\psi$", "giro del rumbo desde el inicio (rad)"),
    (r"$\Delta q_{t,j}-\Delta q_{t-1,j}$", "cambio de la corrección de la\narticulación $j$ entre dos pasos"),
    (r"$0{,}02$", "cambio máximo por paso (rad)"),
    (r"$\bar{e}^{\,2}_{coxa}$", "desviación media de las coxas (°²)"),
    (r"$\Delta\psi_{ciclo}$", "giro en un ciclo completo (°)"),
]
y = 43
for s, t in castiga_izq:
    item(55, y, s, t, ROJO, 8)
    y -= 7.3
y = 43
for s, t in castiga_der:
    largo = "Delta q_{t" in s
    item(103, y, s, t, ROJO, 18.5 if largo else 10, 16 if largo else 19)
    y -= 7.3

ax.text(55, 8.6, r"$w_{act},\ w_{lat},\ w_{giro},\ w_{suav},\ w_{cox},\ w_{gc}$: peso de cada castigo, "
        "elegido para cada marcha.", fontsize=14.5, color="#555555", va="center", style="italic")

salida = sys.argv[1]
fig.savefig(salida, dpi=150, facecolor="white")
print(salida)
