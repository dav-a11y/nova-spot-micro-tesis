"""Código por secciones para explicarlo desde el panel.

En los archivos de Python, cada sección empieza con un comentario «══ SECCIÓN <id> · <título> ══» seguido de
su explicación, y termina en la siguiente sección o en «══ FIN DE SECCIÓN ══». Una misma sección puede tener
varios tramos (se juntan en orden). Del firmware (.ino) se extraen funciones completas por su nombre, sin
tocar el archivo.
"""
from __future__ import annotations

import re
import shutil
import subprocess

from comun import EXP, HERE, RAIZ

FIRMWARE = RAIZ / "02_Hardware/Firmware_y_sistemas_embebidos/movimiento_suspendido_11_servos/movimiento_suspendido_11_servos.ino"
# Archivos con secciones; las del panel se listan en este orden.
PYTHON = [EXP / "entrenar_ppo_real.py", EXP / "ejecutar_politica_robot.py",
          HERE / "comun.py", HERE / "caminata.py", HERE / "sensores.py", HERE / "camaras.py", HERE / "codigo.py",
          HERE / "servidor_panel.py"]
# (id, título, función del firmware, explicación)
FUNCIONES_FIRMWARE = [
    ("fw-streaming", "Firmware: modo streaming (recibe S, responde R)", "modoStreaming",
     "Lleva los 12 servos a BASE, responde STREAM_LISTO y entra en un bucle: por cada línea S,a0..a11 limita "
     "cada servo (±45° alrededor de la base y 3° por línea), corrige las coxas y responde R con los sensores. "
     "Sin líneas durante 300 ms, o con X, termina."),
    ("fw-fin", "Firmware: fin del streaming (coxas sostenidas)", "terminarStreaming",
     "Suelta fémures y tibias (PWM apagado) y deja las coxas sostenidas en su equilibrio, para que la coxa 2 "
     "no caiga por su peso."),
    ("fw-servo", "Firmware: escribir un servo (PCA9685)", "escribirServo",
     "Recorta el ángulo a los topes del canal (TOPE_MIN/TOPE_MAX) y lo convierte en pulso PWM del PCA9685."),
    ("fw-mux", "Firmware: leer un potenciómetro (multiplexor)", "leerCanalMux",
     "Elige el canal del multiplexor analógico 4067 (16 canales), espera 0,5 ms, descarta 3 lecturas y "
     "promedia 4 (en modo streaming) u 8 muestras del ADC del Uno."),
    ("fw-encoder", "Firmware: leer un encoder AS5600", "leerAS5600",
     "Abre el canal del TCA9548A (multiplexor I2C) y lee el ángulo crudo 0-4095 del AS5600; -1 si falla."),
]
# Qué secciones se muestran para cada marcha, además de las comunes.
SECCION_MARCHA = {"gateo": "marcha-gateo", "paso": "marcha-paso", "trote": "marcha-trote",
                  "carrera": "marcha-ciclica", "galope": "marcha-ciclica", "pace": "marcha-pace"}
# Orden pensado para explicar una caminata de principio a fin: la marcha, cómo aprendió la PPO, cómo el PC
# habla con el Arduino, qué hace el firmware y cómo lo muestra el panel.
GRUPOS = [
    ("La marcha", ["ajustes-marcha", "selector-marcha"]),
    ("Entrenamiento PPO (simulación)",
     ["ppo-entorno", "ppo-observacion", "ppo-recompensa", "ppo-paso", "ppo-reinicio", "ppo-evaluacion",
      "ppo-entrenamiento", "ppo-terminos"]),
    ("Del PC al Arduino (ejecutar_politica_robot.py)",
     ["mapa-robot", "modelo-a-servo", "argumentos", "puerto-serie", "arranque", "bucle", "sensor-a-angulo",
      "vigilancia", "registro", "fin"]),
    ("Firmware del Arduino", [f[0] for f in FUNCIONES_FIRMWARE]),
    ("Panel web", None),          # None = todas las secciones «panel-…»
]
MARCADOR = re.compile(r"^\s*# ══ SECCIÓN (\S+) · (.+?) ══\s*$")
FIN = re.compile(r"^\s*# ══ FIN DE SECCIÓN ══\s*$")
# Los comentarios con fecha («# 27-oct: …») son historia del código: se quedan en el código, no en la explicación.
FECHA = re.compile(r"^#\s*\(?\d{1,2}-(ene|feb|mar|abr|may|jun|jul|ago|sep|oct|nov|dic)", re.I)


# ══ SECCIÓN panel-codigo · Extraer las secciones del código ══
# Recorre cada archivo una vez; para cada marcador guarda el título, la explicación (los comentarios que lo
# siguen) y el tramo de código hasta el siguiente marcador.
def _secciones_python(ruta):
    lineas = ruta.read_text().split("\n")
    secciones, actual, i = {}, None, 0
    while i < len(lineas):
        linea = lineas[i]
        m = MARCADOR.match(linea)
        if m or FIN.match(linea):
            actual = None
        if m:
            sid, titulo = m.groups()
            s = secciones.setdefault(sid, {"id": sid, "titulo": titulo, "archivo": ruta, "explicacion": "",
                                           "tramos": []})
            i += 1
            if not s["explicacion"]:          # la explicación es del primer tramo; no se repite en el código
                expl = []
                while i < len(lineas) and lineas[i].strip().startswith("#") and not MARCADOR.match(lineas[i]) \
                        and not FECHA.match(lineas[i].strip()):
                    expl.append(lineas[i].strip().lstrip("#").strip())
                    i += 1
                s["explicacion"] = " ".join(expl)
            actual = {"linea": i + 1, "lineas": []}
            s["tramos"].append(actual)
            continue
        if actual is not None:
            actual["lineas"].append(linea)
        i += 1
    for s in secciones.values():
        for t in s["tramos"]:
            while t["lineas"] and not t["lineas"][-1].strip():
                t["lineas"].pop()
            t["texto"] = "\n".join(t.pop("lineas"))
    return secciones


def _funcion_firmware(nombre):
    """Función de C++ con los comentarios que la preceden (llaves contadas a mano)."""
    lineas = FIRMWARE.read_text(errors="replace").split("\n")
    patron = re.compile(rf"^\w[\w\s\*]*\b{nombre}\s*\(")
    i = next(k for k, l in enumerate(lineas) if patron.match(l))
    ini = i
    while ini > 0 and lineas[ini - 1].strip().startswith("//"):
        ini -= 1
    prof, fin, abierta = 0, i, False
    for k in range(i, len(lineas)):
        prof += lineas[k].count("{") - lineas[k].count("}")
        abierta = abierta or "{" in lineas[k]
        if abierta and prof <= 0:
            fin = k
            break
    return {"linea": ini + 1, "texto": "\n".join(lineas[ini:fin + 1])}


def cargar():
    """Todas las secciones: las de los archivos de Python y las funciones del firmware."""
    secciones = {}
    for ruta in PYTHON:
        if ruta.exists():
            secciones.update(_secciones_python(ruta))
    for sid, titulo, funcion, expl in FUNCIONES_FIRMWARE:
        try:
            secciones[sid] = {"id": sid, "titulo": titulo, "archivo": FIRMWARE, "explicacion": expl,
                              "tramos": [_funcion_firmware(funcion)]}
        except (StopIteration, OSError):
            pass
    return secciones


def indice(secciones):
    """Lista para la página: grupos con sus secciones (sin el código, que se pide aparte)."""
    def meta(s):
        # Datos de una sección para la lista (el código se pide aparte, al abrirla).
        return {"id": s["id"], "titulo": s["titulo"], "explicacion": s["explicacion"],
                "archivo": str(s["archivo"].relative_to(RAIZ)), "linea": s["tramos"][0]["linea"]}
    grupos = [{"grupo": "marcha", "titulo": "Esta marcha",
               "secciones": {m: meta(secciones[sid]) for m, sid in SECCION_MARCHA.items() if sid in secciones}}]
    for titulo, ids in GRUPOS:
        ids = ids or sorted((k for k in secciones if k.startswith("panel-")),
                            key=lambda k: (PYTHON.index(secciones[k]["archivo"]), secciones[k]["tramos"][0]["linea"]))
        grupos.append({"grupo": titulo, "titulo": titulo, "secciones": [meta(secciones[k]) for k in ids if k in secciones]})
    return grupos


# ══ SECCIÓN panel-abrir · Abrir el código en el editor ══
# Solo desde el propio PC (no desde el celular): VS Code en la línea de la sección si está instalado, si no
# el programa predeterminado del sistema.
def abrir(seccion):
    ruta, linea = seccion["archivo"], seccion["tramos"][0]["linea"]
    if shutil.which("code"):
        orden = ["code", "-g", f"{ruta}:{linea}"]
    elif shutil.which("xdg-open"):
        orden = ["xdg-open", str(ruta)]
    else:
        return False, "No hay editor para abrirlo"
    subprocess.Popen(orden, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL, start_new_session=True)
    return True, f"Abierto {ruta.name}:{linea}"
# ══ FIN DE SECCIÓN ══
