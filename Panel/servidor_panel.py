#!/usr/bin/env python3
"""Panel de control web del Nova Spot Micro: elegir la marcha y caminar, simulado o en el robot.

Sirve una página en http://<PC>:8080 para elegir la marcha (gateo, paso, trote, carrera, galope, pace),
el modo (nominal o PPO), la duración y el destino.

- Simulado: no abre el puerto serie. Reproduce la trayectoria nominal de la marcha
  (`entrenar_ppo_real.generar_marcha`, con los parámetros del `metadata.json` de la política elegida); el
  «medido» es esa orden retrasada 87 ms (RETARDO_PASOS) con ruido.
- Robot: lanza `ejecutar_politica_robot.py` con esos mismos parámetros (vigilancia de movimiento activa) y
  lee en vivo su CSV. PARAR le envía Ctrl+C: sale por su `finally`, que manda X, y el firmware sostiene las
  coxas en equilibrio y suelta fémures y tibias. Si no responde en 4 s se mata el proceso; el firmware hace
  lo mismo al pasar 300 ms sin órdenes.

Uso:  .venv-mujoco/bin/python Panel/servidor_panel.py [--puerto 8080] [--serie /dev/ttyACM0]
"""
from __future__ import annotations

import argparse
import csv
import json
import random
import signal
import socket
import subprocess
import sys
import threading
import time
from collections import deque
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path

import numpy as np

HERE = Path(__file__).resolve().parent
EXP = HERE.parent / "Experimentos/entrenamiento_real_20261016"
sys.path.insert(0, str(EXP))
import ejecutar_politica_robot as R  # noqa: E402
E = R.E

# Políticas elegidas (politicas_elegidas_20261105/README.md y politica_pace_20261106/README.md).
# viabilidad: % de episodios simulados viables; parecido: parecido robot–simulación (%), None si no se midió.
MARCHAS = [
    {"id": "gateo", "nombre": "Gateo", "politica": "ppo_v27_gateo_semilla_7013_4100k", "viabilidad": 100,
     "parecido": 90, "descripcion": "Una pata a la vez, con pausas: delantera izquierda, trasera derecha, "
                                    "delantera derecha, trasera izquierda."},
    {"id": "paso", "nombre": "Paso", "politica": "ppo_v24_paso_semilla_4109_200k", "viabilidad": 100,
     "parecido": 85, "descripcion": "Una pata a la vez, en el mismo orden que el gateo, pero sin pausas."},
    {"id": "trote", "nombre": "Trote", "politica": "ppo_v32_trote_semilla_9209_650k", "viabilidad": 60,
     "parecido": 80, "descripcion": "Las patas diagonales se mueven juntas: dos en el aire y dos apoyadas."},
    {"id": "carrera", "nombre": "Carrera", "politica": "ppo_v32_carrera_semilla_9301_500k", "viabilidad": 95,
     "parecido": 83, "descripcion": "Trote rápido con un instante en que las cuatro patas van en el aire."},
    {"id": "galope", "nombre": "Galope", "politica": "ppo_v32_galope_semilla_9407_475k", "viabilidad": 60,
     "parecido": 82, "descripcion": "Primero las traseras y luego las delanteras, casi juntas; las coxas abren "
                                     "al levantar la pata."},
    {"id": "pace", "nombre": "Pace", "politica": "ppo_v34_pace_semilla_9517_1600k", "viabilidad": 100,
     "parecido": None, "descripcion": "Las dos patas de un mismo lado a la vez; las coxas llevan el cuerpo "
                                      "hacia el lado apoyado."},
]
# Orden de las patas en el panel (vista desde arriba): delanteras arriba.
PATAS = [("FL", "front_left"), ("FR", "front_right"), ("RL", "rear_left"), ("RR", "rear_right")]
REGISTROS = EXP / "registros_panel"   # CSV, .config.json e .inicio.txt de cada caminata en el robot
UMBRAL_AIRE_DEG = 0.5          # tibia levantada más que esto = pata en el aire
DURACION_MAX_S = 120


def parametros(m):
    meta = json.loads((EXP / "ppo_v10_robot" / m["politica"] / "metadata.json").read_text())
    return float(meta.get("control_dt", 0.03)), meta.get("marcha", {})


def trayectoria(m):
    """Ciclo nominal de la marcha en grados del modelo: fémur adelante, tibia levantada y coxa abierta."""
    dt, p = parametros(m)
    E.MARCHA = p.get("tipo", m["id"])
    E.FEMUR_AMP_DEG = p.get("femur_deg", E.FEMUR_AMP_DEG)
    E.TIBIA_AMP_DEG = p.get("tibia_deg", E.TIBIA_AMP_DEG)
    E.FASE_MOV_S = p.get("fase_s", E.FASE_MOV_S)
    E.PASO_CICLO_S = p.get("ciclo_paso_s", E.PASO_CICLO_S)
    E.TROTE_CICLO_S = p.get("ciclo_trote_s", E.TROTE_CICLO_S)
    E.APERTURA_DEG = p.get("apertura_deg", E.APERTURA_DEG)
    E.COXA_AMP_DEG = p.get("coxa_deg", E.COXA_AMP_DEG)
    q = E.generar_marcha(dt)
    S = R.STAND
    femur = np.stack([-np.rad2deg(q[:, R.JOINTS.index(f"{n}_femur_joint")] - S[1]) for _, n in PATAS], 1)
    tibia = np.stack([-np.rad2deg(q[:, R.JOINTS.index(f"{n}_tibia_joint")] - S[2]) for _, n in PATAS], 1)
    coxa = np.stack([np.rad2deg(q[:, R.JOINTS.index(f"{n}_coxa_joint")] - S[0]) for _, n in PATAS], 1)
    return dt, femur, tibia, coxa


def argumentos(m, modo, duracion):
    """Argumentos de ejecutar_politica_robot.py para esta caminata (la vigilancia de movimiento queda activa)."""
    dt, p = parametros(m)
    base = ["--duracion-s", f"{duracion:g}"]
    if modo == "ppo":
        return base + ["--politica", f"ppo_v10_robot/{m['politica']}/policy.zip"]
    ciclo = {"gateo": ["--fase", p["fase_s"]], "paso": ["--ciclo-paso", p["ciclo_paso_s"]]}.get(
        p.get("tipo"), ["--ciclo-trote", p["ciclo_trote_s"]])
    return base + [str(x) if isinstance(x, str) else f"{x:g}" for x in
                   ["--marcha", p["tipo"], "--dt", dt, "--femur", p["femur_deg"], "--tibia", p["tibia_deg"],
                    *ciclo, "--apertura", p["apertura_deg"], "--coxa", p["coxa_deg"]]]


def comando(m, modo, duracion):
    """Orden de ejecutar_politica_robot.py que hace esta caminata en el robot real."""
    return "python ejecutar_politica_robot.py " + " ".join(argumentos(m, modo, duracion))


class Caminata:
    """Una sola caminata a la vez, simulada o en el robot; guarda los cuadros para la página."""

    def __init__(self, ciclos, serie):
        self.ciclos, self.serie = ciclos, serie
        self.lock = threading.Lock()
        self.hilo = None
        self.proceso = None
        self.parar_ev = threading.Event()
        self.cuadros = deque(maxlen=2000)
        self.indice = 0
        self.salida = deque(maxlen=40)          # últimas líneas que imprimió ejecutar_politica_robot.py
        self.estado = {"activo": False, "destino": None, "marcha": None, "modo": None, "duracion_s": 0,
                       "t": 0.0, "mensaje": "Listo. Elige una marcha.", "registro": None}

    def arduino(self):
        return Path(self.serie).exists()

    def iniciar(self, mid, modo, duracion, destino):
        with self.lock:
            if self.hilo and self.hilo.is_alive():
                return False, "Ya hay una caminata en curso. Párala primero."
            if destino == "robot" and not self.arduino():
                return False, f"No se encuentra el Arduino en {self.serie}."
            self.parar_ev.clear()
            self.salida.clear()
            if destino == "robot":
                msg = "Preparando el robot: el Uno se reinicia y lleva los servos a la base…"
            elif modo == "nominal":
                msg = "Caminando (simulado)"
            else:
                msg = "Caminando (simulado con la marcha base; la red PPO solo actúa en el robot)"
            self.estado.update(activo=True, destino=destino, marcha=mid, modo=modo, duracion_s=duracion,
                               t=0.0, mensaje=msg, registro=None)
            objetivo = self._robot if destino == "robot" else self._simular
            self.hilo = threading.Thread(target=objetivo, args=(mid, modo, duracion), daemon=True)
            self.hilo.start()
            return True, "ok"

    def parar(self):
        if not self.parar_ev.is_set():
            self.t_parar = time.time()
        self.parar_ev.set()
        with self.lock:
            proceso = self.proceso
        if proceso and proceso.poll() is None:
            # Ctrl+C: ejecutar_politica_robot.py sale por su `finally`, que envía X; el firmware sostiene las
            # coxas en equilibrio y suelta fémures y tibias (terminarStreaming).
            proceso.send_signal(signal.SIGINT)

    def _publicar(self, cuadro):
        with self.lock:
            self.indice += 1
            self.cuadros.append((self.indice, cuadro))
            self.estado["t"] = cuadro["t"]

    def _simular(self, mid, modo, duracion):
        dt, femur, tibia, coxa = self.ciclos[mid]
        n = len(femur)
        rampa = round(1.0 / dt)                 # 1 s desde la postura de pie, como el programa del robot
        total = rampa + round(duracion / dt)
        retardo = R.RETARDO_PASOS
        historial = deque([(np.zeros(4), np.zeros(4))] * (retardo + 1), maxlen=retardo + 1)
        med_f, med_t = np.zeros(4), np.zeros(4)
        t0 = time.time()
        motivo = "Caminata terminada."
        for k in range(total):
            if self.parar_ev.is_set():
                motivo = "Parada con el botón PARAR."
                break
            g = min(1.0, k / rampa)
            i = max(0, k - rampa) % n
            of, ot, oc = g * femur[i], g * tibia[i], g * coxa[i]
            historial.append((of, ot))
            rf, rt = historial[0]
            # Servo simulado: orden retrasada, seguimiento de primer orden y ruido del potenciómetro.
            med_f = med_f + 0.6 * (0.92 * rf - med_f) + np.random.normal(0, 0.35, 4)
            med_t = med_t + 0.6 * (0.92 * rt - med_t) + np.random.normal(0, 0.35, 4)
            self._publicar({"t": round(k * dt, 3), "fase": round(i / n, 3), "rampa": k < rampa,
                            "aire": [bool(x > UMBRAL_AIRE_DEG) for x in ot],
                            "femur": np.round(of, 2).tolist(), "tibia": np.round(ot, 2).tolist(),
                            "coxa": np.round(oc, 2).tolist(),
                            "femur_med": np.round(med_f, 2).tolist(), "tibia_med": np.round(med_t, 2).tolist()})
            espera = t0 + (k + 1) * dt - time.time()
            if espera > 0:
                time.sleep(espera)
        with self.lock:
            self.estado.update(activo=False, mensaje=motivo)

    def _robot(self, mid, modo, duracion):
        m = next(x for x in MARCHAS if x["id"] == mid)
        REGISTROS.mkdir(exist_ok=True)
        csv_ruta = REGISTROS / f"panel_{mid}_{modo}_{duracion:g}s_{time.strftime('%Y%m%d_%H%M%S')}.csv"
        args = argumentos(m, modo, duracion) + ["--puerto", self.serie, "--salida", str(csv_ruta)]
        proceso = subprocess.Popen([sys.executable, "-u", str(EXP / "ejecutar_politica_robot.py"), *args],
                                   cwd=EXP, stdout=subprocess.PIPE, stderr=subprocess.STDOUT, text=True,
                                   bufsize=1, preexec_fn=sigint_normal)
        with self.lock:
            self.proceso = proceso
            self.estado["registro"] = str(csv_ruta.relative_to(HERE.parent))
        threading.Thread(target=self._leer_salida, args=(proceso,), daemon=True).start()
        lector = LectorRegistro(csv_ruta, m)
        avisado = forzado = False
        while proceso.poll() is None:
            for cuadro in lector.nuevos():
                if not avisado and not self.parar_ev.is_set():
                    avisado = True
                    with self.lock:
                        self.estado["mensaje"] = "Caminando en el robot"
                self._publicar(cuadro)
            time.sleep(0.03)
            if self.parar_ev.is_set() and proceso.poll() is None and time.time() - self.t_parar > 4:
                forzado = True
                proceso.kill()                  # sin respuesta: el firmware sostiene coxas a los 300 ms
        for cuadro in lector.nuevos():
            self._publicar(cuadro)
        codigo = proceso.wait()
        if forzado:
            motivo = ("Parada forzada: el programa no respondió a PARAR en 4 s y se cerró. El firmware sostiene las "
                      "coxas al pasar 300 ms sin órdenes; revisa el robot.")
        elif self.parar_ev.is_set():
            motivo = "Parada con el botón PARAR: el firmware sostiene las coxas y suelta fémures y tibias."
        elif codigo == 3:
            motivo = "La vigilancia detuvo la caminata: " + next(
                (l.split(":", 1)[1].strip() for l in reversed(self.salida) if l.startswith("CAMINATA DETENIDA")),
                "los servos no se mueven.")
        elif codigo == 0:
            motivo = "Caminata terminada: el firmware sostiene las coxas y suelta fémures y tibias."
        else:
            motivo = f"El programa terminó con error ({codigo}): " + (self.salida[-1] if self.salida else "")
        with self.lock:
            self.proceso = None
            self.estado.update(activo=False, mensaje=motivo)

    def _leer_salida(self, proceso):
        for linea in proceso.stdout:
            linea = linea.rstrip()
            if not linea:
                continue
            with self.lock:
                self.salida.append(linea)
                if linea.startswith("AVISO") or linea.startswith("Respuesta perdida"):
                    self.estado["mensaje"] = linea

    def desde(self, ultimo):
        with self.lock:
            estado = dict(self.estado, arduino=self.arduino(), serie=self.serie, salida=list(self.salida))
            return [c for j, c in self.cuadros if j > ultimo], self.indice, estado


def sigint_normal():
    """En el proceso hijo: Ctrl+C con su efecto normal. Si el panel se lanzó en segundo plano, el hijo hereda
    SIGINT ignorado, Python no levanta KeyboardInterrupt y PARAR no saldría por el `finally` que envía X."""
    signal.signal(signal.SIGINT, signal.SIG_DFL)


class LectorRegistro:
    """Lee en vivo el CSV de ejecutar_politica_robot.py y lo convierte en cuadros para la página.

    Ángulos en grados de servo respecto a la postura de pie (BASE más la calibración de postura), con el
    signo del modelo: fémur + = adelante, tibia + = levantar, coxa + = abrir. Los medidos salen de los
    sensores con delta_modelo, igual que la observación de la política (referencia en BASE); None si esa
    articulación no tiene sensor.
    """
    def __init__(self, ruta, m):
        self.ruta, self.f, self.cab, self.ref, self.resto = ruta, None, None, None, ""
        self.rampa = round(1.0 / parametros(m)[0])
        self.cal = json.loads(R.CALIBRACION.read_text())
        # Patas del panel (FL, FR, RL, RR) -> número de pata del firmware.
        self.num = [R.NUM_PATA[n] for _, n in PATAS]

    def nuevos(self):
        if self.f is None:
            if not self.ruta.exists():
                return []
            self.f = self.ruta.open(newline="")
        if self.ref is None:
            conf = self.ruta.with_suffix(".config.json")
            try:
                self.ref = json.loads(conf.read_text())["referencias_sensores"]
            except (OSError, ValueError, KeyError):
                return []
        texto = self.resto + self.f.read()
        lineas = texto.split("\n")
        self.resto = lineas.pop()               # línea incompleta: se completa en la próxima lectura
        cuadros = []
        for linea in lineas:
            fila = next(csv.reader([linea]), None)
            if not fila:
                continue
            if self.cab is None:
                self.cab = fila
                continue
            try:
                cuadros.append(self._cuadro(dict(zip(self.cab, fila))))
            except (ValueError, KeyError):
                pass
        return cuadros

    def _cuadro(self, d):
        orden = [int(d[f"orden_{i}"]) for i in range(12)]
        nominal = [int(d[f"nominal_{i}"]) for i in range(12)]
        valores = {n: int(d[n]) for n in R.SENSORES if n in d}
        cal_f = [R.CAL_POSTURA.get(str(p), 0.0) for p in self.num]
        cal_t = [R.CAL_TIBIA.get(str(p), 0.0) for p in self.num]
        rel = lambda g, i, s, c: round(s * (g[i] - R.BASE[i]) - c, 1)          # noqa: E731
        femur = [rel(orden, 3 + p, R.SIGNO_FEMUR[p], c) for p, c in zip(self.num, cal_f)]
        tibia = [rel(orden, 7 + p, R.SIGNO_TIBIA[p], c) for p, c in zip(self.num, cal_t)]
        tibia_nom = [rel(nominal, 7 + p, R.SIGNO_TIBIA[p], c) for p, c in zip(self.num, cal_t)]
        coxa = [rel(orden, p - 1, R.SIGNO_COXA[p], 0.0) for p in self.num]
        med = {}
        for tipo, cal_p in (("femur", cal_f), ("tibia", cal_t)):
            med[tipo] = []
            for p, c in zip(self.num, cal_p):
                nombre = f"{R.PATA[p]}_{tipo}_joint"
                v = None
                if nombre in self.cal and not self.cal[nombre].get("sin_sensor"):
                    try:
                        dq = R.delta_modelo(nombre, valores, self.ref, self.cal)
                        v = None if dq is None else round(-dq - c, 2)
                    except (KeyError, ZeroDivisionError):
                        v = None
                med[tipo].append(v)
        # Pata en el aire según la orden nominal (sin la corrección PPO); 1,5° más de umbral por el redondeo
        # a grados enteros de servo.
        aire = [x > UMBRAL_AIRE_DEG + 1.5 for x in tibia_nom]
        return {"t": round(float(d["t"]), 3), "fase": float(d["fase"]), "rampa": int(d["paso"]) < self.rampa,
                "aire": aire,
                "femur": femur, "tibia": tibia, "coxa": coxa,
                "femur_med": med["femur"], "tibia_med": med["tibia"]}


def patron(femur, tibia, muestras=48):
    """Patas en el aire a lo largo de un ciclo (para el diagrama de apoyos de cada tarjeta)."""
    idx = np.linspace(0, len(tibia), muestras, endpoint=False).astype(int)
    return [[bool(tibia[i, p] > UMBRAL_AIRE_DEG) for p in range(4)] for i in idx]


def crear_manejador(caminata, catalogo):
    estatico = HERE / "static"

    class Manejador(BaseHTTPRequestHandler):
        def log_message(self, *a):
            pass

        def _json(self, datos, codigo=200):
            cuerpo = json.dumps(datos).encode()
            self.send_response(codigo)
            self.send_header("Content-Type", "application/json; charset=utf-8")
            self.send_header("Content-Length", str(len(cuerpo)))
            self.end_headers()
            self.wfile.write(cuerpo)

        def do_GET(self):
            if self.path in ("/", "/index.html"):
                cuerpo = (estatico / "index.html").read_bytes()
                self.send_response(200)
                self.send_header("Content-Type", "text/html; charset=utf-8")
                self.send_header("Content-Length", str(len(cuerpo)))
                self.end_headers()
                self.wfile.write(cuerpo)
            elif self.path == "/api/marchas":
                self._json({"marchas": catalogo})
            elif self.path == "/api/estado":
                self._json(caminata.desde(10**12)[2])
            elif self.path == "/api/eventos":
                self.send_response(200)
                self.send_header("Content-Type", "text/event-stream")
                self.send_header("Cache-Control", "no-cache")
                self.end_headers()
                ultimo = caminata.desde(10**12)[1]
                try:
                    while True:
                        cuadros, ultimo, estado = caminata.desde(ultimo)
                        msg = json.dumps({"cuadros": cuadros, "estado": estado})
                        self.wfile.write(f"data: {msg}\n\n".encode())
                        self.wfile.flush()
                        time.sleep(0.05)
                except (BrokenPipeError, ConnectionResetError):
                    pass
            else:
                self.send_error(404)

        def do_POST(self):
            largo = int(self.headers.get("Content-Length", 0) or 0)
            try:
                datos = json.loads(self.rfile.read(largo) or b"{}")
            except json.JSONDecodeError:
                return self._json({"error": "JSON no válido"}, 400)
            if self.path == "/api/parar":
                caminata.parar()
                return self._json({"ok": True})
            if self.path == "/api/caminar":
                mid, modo = datos.get("marcha"), datos.get("modo", "nominal")
                destino = datos.get("destino", "simulado")
                if mid not in caminata.ciclos or modo not in ("nominal", "ppo") \
                        or destino not in ("simulado", "robot"):
                    return self._json({"error": "Marcha, modo o destino desconocidos"}, 400)
                if not datos.get("confirmado"):
                    return self._json({"error": "Confirma que el robot está suspendido"}, 400)
                try:
                    duracion = float(datos.get("duracion_s", 20))
                except (TypeError, ValueError):
                    return self._json({"error": "Duración no válida"}, 400)
                duracion = min(max(duracion, 2.0), DURACION_MAX_S)
                ok, msg = caminata.iniciar(mid, modo, duracion, destino)
                m = next(x for x in MARCHAS if x["id"] == mid)
                return self._json({"ok": ok, "mensaje": msg, "comando": comando(m, modo, duracion)},
                                  200 if ok else 409)
            self.send_error(404)

    return Manejador


def ip_local():
    try:
        with socket.socket(socket.AF_INET, socket.SOCK_DGRAM) as s:
            s.connect(("10.255.255.255", 1))
            return s.getsockname()[0]
    except OSError:
        return "127.0.0.1"


def main():
    p = argparse.ArgumentParser(description=__doc__.split("\n")[0])
    p.add_argument("--puerto", type=int, default=8080)
    p.add_argument("--host", default="0.0.0.0", help="0.0.0.0 para abrirlo también desde el celular")
    p.add_argument("--serie", default="/dev/ttyACM0", help="puerto del Arduino Uno")
    a = p.parse_args()

    ciclos, catalogo = {}, []
    for m in MARCHAS:
        dt, femur, tibia, coxa = trayectoria(m)
        ciclos[m["id"]] = (dt, femur, tibia, coxa)
        _, par = parametros(m)
        catalogo.append({**m, "ciclo_s": round(len(femur) * dt, 2), "dt": dt, "parametros": par,
                         "patron": patron(femur, tibia),
                         "comando_ppo": comando(m, "ppo", 20), "comando_nominal": comando(m, "nominal", 20)})
    caminata = Caminata(ciclos, a.serie)
    servidor = ThreadingHTTPServer((a.host, a.puerto), crear_manejador(caminata, catalogo))
    servidor.daemon_threads = True
    print(f"Panel en http://localhost:{a.puerto}  (celular en la misma red: http://{ip_local()}:{a.puerto})")
    print(f"Arduino en {a.serie}: {'conectado' if caminata.arduino() else 'no conectado'}. Ctrl+C para salir.")
    try:
        servidor.serve_forever()
    except KeyboardInterrupt:
        caminata.parar()                         # una caminata en curso sale por su `finally` (envía X)
        if caminata.hilo:
            caminata.hilo.join(timeout=6)


if __name__ == "__main__":
    random.seed(0)
    main()
