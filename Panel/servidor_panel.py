#!/usr/bin/env python3
"""Panel de control web del Nova Spot Micro (etapa 1: modo simulado).

Sirve una página en http://<PC>:8080 para elegir la marcha (gateo, paso, trote, carrera, galope, pace),
el modo (nominal o PPO) y la duración, y para caminar y parar. En esta etapa no se abre el puerto serie:
la caminata se simula con la trayectoria nominal real de cada marcha, generada por
`entrenar_ppo_real.generar_marcha` con los parámetros del `metadata.json` de la política elegida, y el
«medido» es esa orden retrasada 87 ms (RETARDO_PASOS) con ruido. La página muestra además la orden que se
ejecutaría en el robot con `ejecutar_politica_robot.py`.

Uso:  .venv-mujoco/bin/python Panel/servidor_panel.py [--puerto 8080]
"""
from __future__ import annotations

import argparse
import json
import random
import socket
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


def comando(m, modo, duracion):
    """Orden de ejecutar_politica_robot.py que haría esta caminata en el robot real."""
    dt, p = parametros(m)
    base = f"python ejecutar_politica_robot.py --duracion-s {duracion:g}"
    if modo == "ppo":
        return f"{base} --politica ppo_v10_robot/{m['politica']}/policy.zip"
    ciclo = {"gateo": f"--fase {p['fase_s']:g}", "paso": f"--ciclo-paso {p['ciclo_paso_s']:g}"}.get(
        p.get("tipo"), f"--ciclo-trote {p['ciclo_trote_s']:g}")
    return (f"{base} --marcha {p['tipo']} --dt {dt:g} --femur {p['femur_deg']:g} --tibia {p['tibia_deg']:g} "
            f"{ciclo} --apertura {p['apertura_deg']:g} --coxa {p['coxa_deg']:g}")


class Caminata:
    """Una sola caminata simulada a la vez; guarda los cuadros para la página."""

    def __init__(self, ciclos):
        self.ciclos = ciclos
        self.lock = threading.Lock()
        self.hilo = None
        self.parar_ev = threading.Event()
        self.cuadros = deque(maxlen=2000)
        self.indice = 0
        self.estado = {"activo": False, "marcha": None, "modo": None, "duracion_s": 0, "t": 0.0,
                       "mensaje": "Listo. Elige una marcha."}

    def iniciar(self, mid, modo, duracion):
        with self.lock:
            if self.hilo and self.hilo.is_alive():
                return False, "Ya hay una caminata en curso. Párala primero."
            self.parar_ev.clear()
            self.estado.update(activo=True, marcha=mid, modo=modo, duracion_s=duracion, t=0.0,
                               mensaje="Caminando (simulado)" if modo == "nominal" else
                               "Caminando (simulado con la marcha base; la red PPO solo actúa en el robot)")
            self.hilo = threading.Thread(target=self._correr, args=(mid, duracion), daemon=True)
            self.hilo.start()
            return True, "ok"

    def parar(self):
        self.parar_ev.set()

    def _correr(self, mid, duracion):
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
            t = k * dt
            cuadro = {"t": round(t, 3), "fase": round(i / n, 3), "rampa": k < rampa,
                      "aire": [bool(x > UMBRAL_AIRE_DEG) for x in ot],
                      "femur": np.round(of, 2).tolist(), "tibia": np.round(ot, 2).tolist(),
                      "coxa": np.round(oc, 2).tolist(),
                      "femur_med": np.round(med_f, 2).tolist(), "tibia_med": np.round(med_t, 2).tolist()}
            with self.lock:
                self.indice += 1
                self.cuadros.append((self.indice, cuadro))
                self.estado["t"] = round(t, 2)
            espera = t0 + (k + 1) * dt - time.time()
            if espera > 0:
                time.sleep(espera)
        with self.lock:
            self.estado.update(activo=False, mensaje=motivo)

    def desde(self, ultimo):
        with self.lock:
            return [c for j, c in self.cuadros if j > ultimo], self.indice, dict(self.estado)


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
                self._json({"modo_robot": "simulado", "marchas": catalogo})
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
                if mid not in caminata.ciclos or modo not in ("nominal", "ppo"):
                    return self._json({"error": "Marcha o modo desconocidos"}, 400)
                if not datos.get("confirmado"):
                    return self._json({"error": "Confirma que el robot está suspendido"}, 400)
                try:
                    duracion = float(datos.get("duracion_s", 20))
                except (TypeError, ValueError):
                    return self._json({"error": "Duración no válida"}, 400)
                duracion = min(max(duracion, 2.0), DURACION_MAX_S)
                ok, msg = caminata.iniciar(mid, modo, duracion)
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
    a = p.parse_args()

    ciclos, catalogo = {}, []
    for m in MARCHAS:
        dt, femur, tibia, coxa = trayectoria(m)
        ciclos[m["id"]] = (dt, femur, tibia, coxa)
        _, par = parametros(m)
        catalogo.append({**m, "ciclo_s": round(len(femur) * dt, 2), "dt": dt, "parametros": par,
                         "patron": patron(femur, tibia),
                         "comando_ppo": comando(m, "ppo", 20), "comando_nominal": comando(m, "nominal", 20)})
    caminata = Caminata(ciclos)
    servidor = ThreadingHTTPServer((a.host, a.puerto), crear_manejador(caminata, catalogo))
    servidor.daemon_threads = True
    print(f"Panel en http://localhost:{a.puerto}  (celular en la misma red: http://{ip_local()}:{a.puerto})")
    print("Modo simulado: no se abre el puerto del Arduino. Ctrl+C para salir.")
    try:
        servidor.serve_forever()
    except KeyboardInterrupt:
        pass


if __name__ == "__main__":
    random.seed(0)
    main()
