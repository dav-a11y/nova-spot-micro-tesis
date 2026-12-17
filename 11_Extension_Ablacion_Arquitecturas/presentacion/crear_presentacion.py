#!/usr/bin/env python3
"""Presentación corta de la ablación de arquitecturas (17-dic-2026). Necesita python-pptx.
Uso: python crear_presentacion.py  →  Ablacion_arquitecturas.pptx (luego LibreOffice → PDF)."""
from pathlib import Path

import pandas as pd
from pptx import Presentation
from pptx.chart.data import CategoryChartData
from pptx.dml.color import RGBColor
from pptx.enum.chart import XL_CHART_TYPE, XL_LEGEND_POSITION, XL_LABEL_POSITION
from pptx.enum.shapes import MSO_SHAPE
from pptx.enum.text import PP_ALIGN, MSO_ANCHOR
from pptx.util import Inches, Pt

AQUI = Path(__file__).resolve().parent
G = AQUI.parent / "graficas"
DATOS = AQUI.parents[1] / "06_Aprendizaje_PPO/entrenamiento_real_20261016/ablacion_arquitecturas_20261217"

NAVY, TINTA, GRIS, CLARO, BLANCO = "1E2761", "1F2330", "5B6170", "EEF1F6", "FFFFFF"
VERDE, ROJO = "2B8A3E", "C92A2A"
COL = {"base": "257DE0", "a1": "F47230", "a3": "00B894", "a4": "F2A600", "a5": "EE7FAC"}
TIT, CUERPO = "Cambria", "Calibri"
rgb = RGBColor.from_string

prs = Presentation()
prs.slide_width, prs.slide_height = Inches(13.333), Inches(7.5)
VACIA = prs.slide_layouts[6]
n_diap = [0]


def fondo(s, color):
    f = s.background.fill
    f.solid(); f.fore_color.rgb = rgb(color)


def texto(s, x, y, w, h, contenido, tam=16, color=TINTA, negrita=False, fuente=CUERPO, alin=PP_ALIGN.LEFT,
          ancla=MSO_ANCHOR.TOP, nombre=None):
    """contenido: str o lista de párrafos; cada párrafo str o lista de (texto, {opciones}) ."""
    tb = s.shapes.add_textbox(Inches(x), Inches(y), Inches(w), Inches(h))
    if nombre:
        tb.name = nombre
    tf = tb.text_frame; tf.word_wrap = True; tf.vertical_anchor = ancla
    tf.margin_left = tf.margin_right = Inches(0.05)
    parrafos = contenido if isinstance(contenido, list) else [contenido]
    for i, p in enumerate(parrafos):
        par = tf.paragraphs[0] if i == 0 else tf.add_paragraph()
        par.alignment = alin
        par.space_after = Pt(6)
        trozos = p if isinstance(p, list) else [(p, {})]
        for t, o in trozos:
            r = par.add_run(); r.text = t
            r.font.size = Pt(o.get("tam", tam)); r.font.name = o.get("fuente", fuente)
            r.font.bold = o.get("negrita", negrita); r.font.color.rgb = rgb(o.get("color", color))
            r.font.italic = o.get("cursiva", False)
    return tb


def diapositiva(titulo, oscuro=False):
    s = prs.slides.add_slide(VACIA)
    n_diap[0] += 1
    fondo(s, NAVY if oscuro else BLANCO)
    if titulo:
        texto(s, 0.6, 0.35, 12.1, 0.9, titulo, tam=30, negrita=True, fuente=TIT,
              color=BLANCO if oscuro else NAVY, nombre="Título")
    texto(s, 12.2, 7.0, 0.9, 0.35, str(n_diap[0]), tam=11, color="9AA3B5" if oscuro else GRIS, alin=PP_ALIGN.RIGHT)
    return s


def tarjeta(s, x, y, w, h, color=CLARO):
    c = s.shapes.add_shape(MSO_SHAPE.ROUNDED_RECTANGLE, Inches(x), Inches(y), Inches(w), Inches(h))
    c.adjustments[0] = 0.08
    c.fill.solid(); c.fill.fore_color.rgb = rgb(color); c.line.fill.background(); c.shadow.inherit = False
    return c


def imagen(s, nombre, x, y, w=None, h=None):
    return s.shapes.add_picture(str(G / nombre), Inches(x), Inches(y), Inches(w) if w else None,
                                Inches(h) if h else None)


def tabla(s, filas, x, y, w, h, anchos=None, tam=13, resaltar=(), izq=(0,)):
    t = s.shapes.add_table(len(filas), len(filas[0]), Inches(x), Inches(y), Inches(w), Inches(h)).table
    if anchos:
        for j, a in enumerate(anchos):
            t.columns[j].width = Inches(a)
    for i, fila in enumerate(filas):
        for j, v in enumerate(fila):
            c = t.cell(i, j); c.text = str(v)
            c.fill.solid()
            c.fill.fore_color.rgb = rgb(NAVY if i == 0 else (CLARO if i % 2 else BLANCO))
            c.margin_left = c.margin_right = Inches(0.06)
            c.vertical_anchor = MSO_ANCHOR.MIDDLE
            for p in c.text_frame.paragraphs:
                p.alignment = PP_ALIGN.LEFT if j in izq else PP_ALIGN.CENTER
                for r in p.runs:
                    r.font.size = Pt(tam); r.font.name = CUERPO
                    r.font.color.rgb = rgb(BLANCO if i == 0 else TINTA)
                    r.font.bold = i == 0 or j == 0 or (i, j) in resaltar
                    if (i, j) in resaltar:
                        r.font.color.rgb = rgb(VERDE)
    return t


r = pd.read_csv(DATOS / "resumen.csv")
v = lambda m, q: r[(r.marcha == m) & (r.red == q)].iloc[0]
ARQS = ["base", "a1", "a3", "a4", "a5"]
MARCHAS = ["trote", "galope", "carrera"]
TESIS = {"trote": 51.7, "galope": 33.3, "carrera": 95.0}

# 1 · portada ───────────────────────────────────────────────────────────────────────────────────────────────────
s = diapositiva(None, oscuro=True)
texto(s, 0.8, 1.2, 11.5, 2.1, "Ablación de arquitecturas de red PPO", tam=44, negrita=True, fuente=TIT, color=BLANCO)
texto(s, 0.8, 3.55, 11.5, 0.8, "¿Qué red aprende mejor cada marcha del Nova Spot Micro, y por qué?", tam=22,
      color="CADCFC")
texto(s, 0.8, 5.3, 11.5, 0.9, ["Extensión del proyecto · 17 de diciembre de 2026",
                               "5 redes × 3 marchas × 3 semillas = 45 entrenamientos en MuJoCo"], tam=16, color="9AA3B5")
for k, q in enumerate(ARQS):
    c = s.shapes.add_shape(MSO_SHAPE.OVAL, Inches(0.85 + k * 0.45), Inches(4.45), Inches(0.3), Inches(0.3))
    c.fill.solid(); c.fill.fore_color.rgb = rgb(COL[q]); c.line.fill.background()

# 2 · qué se comparó ────────────────────────────────────────────────────────────────────────────────────────────
s = diapositiva("Qué se comparó: 5 redes, todo lo demás igual")
imagen(s, "01_redes.png", 4.3, 1.35, w=8.6)
tarjeta(s, 0.6, 1.45, 3.4, 5.4)
texto(s, 0.8, 1.6, 3.0, 5.2, [
    [("Ablación", {"negrita": True, "color": NAVY, "tam": 18})],
    "Cambiar una sola pieza (la red) y dejar igual recompensa, servos, marcha y PPO.",
    [("Actor", {"negrita": True}), (": decide las 12 correcciones.", {})],
    [("Crítico", {"negrita": True}), (": estima qué tan buena es la situación.", {})],
    [("Marchas", {"negrita": True}), (": trote, galope y carrera (las que no llegaban al 100 %).", {})],
    [("Prueba", {"negrita": True}), (": mejor copia de cada semilla en 60 episodios nuevos.", {})]], tam=15)

# 3 · cuadro comparativo ────────────────────────────────────────────────────────────────────────────────────────
s = diapositiva("Cuadro comparativo de viabilidad")
filas = [["Marcha", "Tesis", "base", "a1", "a3", "a4", "a5"]]
resaltar = []
for i, m in enumerate(MARCHAS, 1):
    vals = [v(m, q).viabilidad_60ep_media for q in ARQS]
    filas.append([m.capitalize(), f"{TESIS[m]:.1f} %"] +
                 [f"{v(m, q).viabilidad_60ep_media:.1f} ± {v(m, q).viabilidad_60ep_desv:.0f}" for q in ARQS])
    resaltar.append((i, 2 + vals.index(max(vals))))
medias = [sum(v(m, q).viabilidad_60ep_media for m in MARCHAS) / 3 for q in ARQS]
filas.append(["Media", "60,0 %"] + [f"{x:.1f}" for x in medias])
resaltar.append((4, 2 + medias.index(max(medias))))
minimos = [min(pd.read_csv(DATOS / "resumen_semillas.csv").query("red == @q").viabilidad_60ep) for q in ARQS]
filas.append(["Peor semilla", "—"] + [f"{x:.1f}" for x in minimos])
resaltar.append((5, 2 + minimos.index(max(minimos))))
tabla(s, filas, 0.6, 1.5, 8.4, 3.6, anchos=[1.5, 1.0, 1.18, 1.18, 1.18, 1.18, 1.18], tam=14, resaltar=resaltar)
texto(s, 0.6, 5.3, 8.4, 1.2, [[("Verde", {"negrita": True, "color": VERDE}),
                               (" = mejor de la fila. Media ± desviación de 3 semillas. a3 en trote no aprendió: "
                                "camina igual que la marcha nominal.", {})]], tam=13, color=GRIS)
for k, (num, lab, col) in enumerate([("80 %", "galope con a5\n(tesis: 33 %)", COL["a5"]),
                                      ("97,8 %", "carrera con a1\n(tesis: 95 %)", COL["a1"]),
                                      ("81,8 %", "media de a4, la más\nfiable (peor semilla 51,7 %)", COL["a4"])]):
    tarjeta(s, 9.5, 1.5 + k * 1.75, 3.25, 1.55)
    texto(s, 9.65, 1.55 + k * 1.75, 3.0, 0.75, num, tam=34, negrita=True, fuente=TIT, color=TINTA)
    texto(s, 9.65, 2.27 + k * 1.75, 3.0, 0.75, lab, tam=13, color=GRIS)

# 4 · gráfico de barras nativo ──────────────────────────────────────────────────────────────────────────────────
s = diapositiva("Viabilidad por marcha: tesis frente a las 5 redes")
cd = CategoryChartData()
cd.categories = ["Trote", "Galope", "Carrera"]
cd.add_series("tesis", [TESIS[m] for m in MARCHAS])
for q in ARQS:
    cd.add_series(q, [round(v(m, q).viabilidad_60ep_media, 1) for m in MARCHAS])
gf = s.shapes.add_chart(XL_CHART_TYPE.COLUMN_CLUSTERED, Inches(0.6), Inches(1.4), Inches(8.9), Inches(5.6), cd)
ch = gf.chart
ch.has_legend = True; ch.legend.position = XL_LEGEND_POSITION.TOP; ch.legend.include_in_layout = False
ch.legend.font.size = Pt(13); ch.legend.font.name = CUERPO
for serie, color in zip(ch.series, ["8C93A3"] + [COL[q] for q in ARQS]):
    serie.format.fill.solid(); serie.format.fill.fore_color.rgb = rgb(color)
pl = ch.plots[0]; pl.gap_width = 60; pl.overlap = -5
pl.has_data_labels = True
pl.data_labels.font.size = Pt(10); pl.data_labels.font.name = CUERPO; pl.data_labels.font.color.rgb = rgb(GRIS)
pl.data_labels.number_format = '0'; pl.data_labels.number_format_is_linked = False
pl.data_labels.position = XL_LABEL_POSITION.OUTSIDE_END
va = ch.value_axis; va.maximum_scale = 110; va.minimum_scale = 0; va.has_major_gridlines = True
va.major_gridlines.format.line.color.rgb = rgb("E3E5EA"); va.tick_labels.font.size = Pt(11)
va.tick_labels.font.color.rgb = rgb(GRIS); va.format.line.fill.background()
ch.category_axis.tick_labels.font.size = Pt(14); ch.category_axis.tick_labels.font.color.rgb = rgb(TINTA)
tarjeta(s, 9.8, 1.5, 3.0, 5.4)
texto(s, 9.95, 1.65, 2.7, 5.2, [
    [("Trote", {"negrita": True, "color": NAVY})], "base, a4 y a5 empatan (~85 %).",
    [("Galope", {"negrita": True, "color": NAVY})], "a5 gana (80 %); 4 redes duplican a la tesis.",
    [("Carrera", {"negrita": True, "color": NAVY})], "a1 (97,8 %) y a4 (93,9 %) igualan a la tesis.",
    [("a3 (todo ReLU)", {"negrita": True, "color": ROJO})], "No aprende: 0 % en galope."], tam=14)

# 5 · semillas + convergencia ───────────────────────────────────────────────────────────────────────────────────
s = diapositiva("Fiabilidad y velocidad: la media no lo dice todo")
imagen(s, "05_semillas.png", 0.4, 1.5, w=7.8)
filas = [["Marcha", "Más rápida en converger", "Pasos", "Horas"],
         ["Trote", "base", "1,40 M", "0,83 h"],
         ["Galope", "a5", "3,51 M", "2,17 h"],
         ["Carrera", "a4 (a5 casi igual)", "0,78 M", "0,48 h"]]
tabla(s, filas, 8.4, 1.45, 4.4, 2.0, anchos=[1.1, 1.7, 0.8, 0.8], tam=13)
texto(s, 8.4, 3.75, 4.4, 3.3, [
    [("Cada punto es una semilla.", {"negrita": True})],
    "a1 en carrera: 3 semillas juntas (93–100 %) → fiable.",
    "base y a5 en carrera: una semilla ~100 %, otra 5–8 % → dependen de la suerte.",
    "a3 nunca converge.",
    [("Conclusión: usar al menos 3 semillas.", {"negrita": True, "color": NAVY})]], tam=14)
texto(s, 0.6, 4.35, 7.4, 0.5, "Convergencia: la media móvil de 100 episodios se queda en ±2 % de su valor final.",
      tam=11, color=GRIS)

# 6 · tanh vs relu ──────────────────────────────────────────────────────────────────────────────────────────────
s = diapositiva("Por qué (1): tanh tiene techo, ReLU no")
imagen(s, "02_tanh_relu.png", 0.5, 1.4, w=8.4)
tarjeta(s, 9.2, 1.5, 3.6, 4.3)
texto(s, 9.4, 1.65, 3.2, 5.1, [
    [("tanh", {"negrita": True, "color": "3B5BDB", "tam": 18})],
    "Sale entre −1 y 1. Con entradas grandes se satura y deja pasar < 6 % del gradiente.",
    [("ReLU", {"negrita": True, "color": "E8590C", "tam": 18})],
    "Crece sin límite: no se satura por arriba, pero tampoco tiene freno.",
    "Si su entrada siempre es negativa, la neurona muere (gradiente 0)."], tam=14)

# 7 · presupuesto de gradiente ──────────────────────────────────────────────────────────────────────────────────
s = diapositiva("Por qué (2): el crítico ReLU se come el gradiente")
imagen(s, "04_presupuesto_gradiente.png", 0.5, 1.35, w=12.3)
tarjeta(s, 0.6, 5.65, 12.1, 1.25)
texto(s, 0.8, 5.72, 11.8, 1.15, [
    [("PPO recorta el gradiente total (actor + crítico) a 0,5. ", {"negrita": True}),
     ("Con recompensas de miles, el crítico de a3 llega a 1 200 000 y al actor le queda el 0,2 % de un paso: "
      "no aprende. Con cierre tanh, el crítico queda acotado (150–4 000) y el actor recibe 76–100 %.", {})]], tam=15)

# 8 · prueba: dinámica galope + tabla ───────────────────────────────────────────────────────────────────────────
s = diapositiva("Por qué (3): el actor de a3 quedó congelado")
imagen(s, "11_dinamica_galope.png", 0.5, 1.3, h=5.9)
filas = [["Galope", "base", "a3"], ["Cambio del actor (KL)", "0,007", "0,00000002"],
         ["Exploración al final", "0,93", "1,0002"], ["Acción media", "1,4", "0,03"],
         ["Neuronas muertas (crítico)", "—", "30–45 %"], ["Viabilidad", "55,6 %", "0 %"]]
tabla(s, filas, 8.7, 1.5, 4.1, 3.1, anchos=[2.1, 0.9, 1.1], tam=13)
texto(s, 8.7, 4.9, 4.1, 2.0, ["La exploración de a3 sigue en 1,0 (igual que al nacer) durante 5 millones de pasos: "
                              "el actor nunca cambió.",
                              "Línea verde plana en los cuatro paneles."], tam=14)

# 9 · prueba de control ─────────────────────────────────────────────────────────────────────────────────────────
s = diapositiva("Control: con recompensa pequeña, a3 sí aprende")
imagen(s, "12_dinamica_carrera.png", 0.5, 1.3, h=5.9)
tarjeta(s, 8.7, 1.5, 4.1, 5.3)
texto(s, 8.9, 1.65, 3.7, 5.1, [
    "En la etapa 1 de la carrera las recompensas son ~25 veces más pequeñas.",
    [("a3 recibe el 99,5 % del paso", {"negrita": True}), (", su exploración baja a 0,72 y camina en el 90 / 40 / 90 % "
                                                           "de los episodios.", {})],
    [("Conclusión: ", {"negrita": True, "color": NAVY}),
     ("el problema no es ReLU sola, sino crítico sin techo + recompensas grandes + recorte compartido.", {})],
    [("Escalar la recompensa no sirvió: a3 aprendió a caerse antes.", {"cursiva": True, "color": GRIS})]], tam=14)

# 10 · por qué cada red ─────────────────────────────────────────────────────────────────────────────────────────
s = diapositiva("Por qué cada red quedó donde quedó")
filas = [["Red", "Resultado", "Por qué"],
         ["base 64t-64t", "Trote 84 %, galope 56 %", "Sin problema de gradiente, pero poca capacidad para correcciones grandes"],
         ["a1 128t-64t-32t", "Carrera 97,8 % (la más pareja)", "Más capacidad y crítico acotado desde el inicio; su 62 % en trote no se pudo explicar"],
         ["a3 64r-64r", "0 % galope, 9 % carrera", "Crítico ReLU sin techo: el actor no recibe gradiente"],
         ["a4 128r-64t", "La más fiable: 81,8 % de media", "ReLU ancha = capacidad; cierre tanh = crítico acotado; arranca más tarde"],
         ["a5 128r-64r-32t", "Galope 80 %, trote 85,6 %", "Igual que a4 con una capa más: el crítico más preciso en galope; una semilla falla en carrera"]]
t = tabla(s, filas, 0.6, 1.45, 12.1, 5.2, anchos=[2.3, 3.3, 6.5], tam=15, izq=(0, 1, 2))
for i, q in enumerate(ARQS, 1):
    t.cell(i, 0).text_frame.paragraphs[0].runs[0].font.color.rgb = rgb(COL[q] if q != "a4" else "C77C00")

# 11 · conclusiones ─────────────────────────────────────────────────────────────────────────────────────────────
s = diapositiva("Conclusiones", oscuro=True)
for k, (num, txt) in enumerate([
        ("1", "La red de la tesis se puede mejorar: galope 33 → 80 % (a5); trote 52 → ~85\u00a0%."),
        ("2", "Ninguna red gana en todo. Trote: basta la base. Galope y carrera: más capacidad."),
        ("3", "La más fiable en conjunto: a4 (128 ReLU → 64 tanh)."),
        ("4", "Regla: entrada ancha ReLU, última capa tanh, revisar la KL del actor y usar ≥ 3 semillas.")]):
    c = s.shapes.add_shape(MSO_SHAPE.OVAL, Inches(0.8), Inches(1.65 + k * 1.2), Inches(0.7), Inches(0.7))
    c.fill.solid(); c.fill.fore_color.rgb = rgb(COL[ARQS[[0, 1, 3, 4][k]]]); c.line.fill.background()
    c.text_frame.text = num
    p = c.text_frame.paragraphs[0]; p.alignment = PP_ALIGN.CENTER
    p.runs[0].font.size = Pt(22); p.runs[0].font.bold = True; p.runs[0].font.color.rgb = rgb(BLANCO)
    texto(s, 1.8, 1.65 + k * 1.2, 10.8, 0.75, txt, tam=20, color=BLANCO, ancla=MSO_ANCHOR.MIDDLE)
texto(s, 0.8, 6.55, 11.5, 0.5, "Límites: 3 semillas por red; solo simulación (MuJoCo); la causa se midió, falta "
      "probar cambiando max_grad_norm.", tam=13, color="9AA3B5")

prs.save(AQUI / "Ablacion_arquitecturas.pptx")
print("ok", n_diap[0], "diapositivas")
