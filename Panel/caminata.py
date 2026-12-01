"""Caminatas del panel: una sola a la vez, simulada o en el robot físico a través del Arduino."""
from __future__ import annotations

import csv
import json
import os
import signal
import subprocess

import threading
import time
from collections import deque
from pathlib import Path

import numpy as np

from comun import (CAMARAS, MARCHAS, PRINCIPAL, TIBIA1_FIJA_DEG, R, argumentos_robot, nombre_grabacion,
                   parametros)
from sensores import REF_SIM, Procesador, sensores_simulados


class Caminata:
    """Lleva la caminata en curso y guarda los cuadros que la página va pidiendo."""

    def __init__(self, ciclos, serie):
        """ciclos: ciclo nominal de cada marcha (comun.trayectoria); serie: puerto del Arduino."""
        self.ciclos, self.serie = ciclos, serie
        self.cal = json.loads(R.CALIBRACION.read_text())
        self.lock = threading.Lock()
        self.hilo = None
        self.proceso = None
        self.parar_ev = threading.Event()
        self.t_parar = 0.0
        self.cuadros = deque(maxlen=2000)
        self.indice = 0
        self.salida = deque(maxlen=40)          # últimas líneas que imprimió ejecutar_politica_robot.py
        self.estado = {"activo": False, "destino": None, "marcha": None, "modo": None, "duracion_s": 0,
                       "t": 0.0, "mensaje": "Listo. Elige una marcha.", "registro": None}

    def arduino(self):
        """¿Está conectado el Uno? (existe el dispositivo del puerto serie)."""
        return Path(self.serie).exists()

    # ══ SECCIÓN panel-iniciar · Iniciar y parar ══
    # Solo una caminata a la vez. PARAR, en el robot, envía Ctrl+C (SIGINT) a ejecutar_politica_robot.py:
    # sale por su `finally`, que manda X, y el firmware sostiene las coxas y suelta fémures y tibias.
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
        """Pide parar; en el robot envía Ctrl+C al ejecutor de la marcha (ver _robot: a los 4 s se fuerza)."""
        if not self.parar_ev.is_set():
            self.t_parar = time.time()
        self.parar_ev.set()
        with self.lock:
            proceso = self.proceso
        if proceso and proceso.poll() is None:
            hijo = ejecutor_de(proceso.pid)
            if hijo:
                try:
                    os.kill(hijo, signal.SIGINT)
                except ProcessLookupError:
                    pass

    def _publicar(self, cuadro):
        """Guarda un cuadro numerado; la página pide los que tengan número mayor al último que recibió."""
        with self.lock:
            self.indice += 1
            self.cuadros.append((self.indice, cuadro))
            self.estado["t"] = cuadro["t"]

    # ══ SECCIÓN panel-simular · Caminata simulada ══
    # Mismo camino que en el robot, sin abrir el puerto: la marcha nominal se pasa a grados de servo con
    # a_grados_servo (como ejecutar_politica_robot.py), cada servo sigue su orden con 87 ms de retardo y los
    # sensores se fabrican con la calibración inversa, incluidas las fallas conocidas. Así la página muestra
    # lo mismo que mostrará con el robot.
    def _simular(self, mid, modo, duracion):
        dt, q, _ = self.ciclos[mid]
        n = len(q)
        rampa = round(1.0 / dt)                 # 1 s desde la postura de pie, como el programa del robot
        total = rampa + round(duracion / dt)
        stand = np.tile(R.STAND, 4).astype(float)
        proc = Procesador(REF_SIM, dt, self.cal)
        historial = deque(maxlen=R.RETARDO_PASOS + 1)
        actual = np.array(R.BASE, float)
        t0 = time.time()
        motivo = "Caminata terminada."
        for k in range(total):
            if self.parar_ev.is_set():
                motivo = "Parada con el botón PARAR."
                break
            if k < rampa:
                q_nom, fase = stand + (k + 1) / rampa * (q[0] - stand), 0.0
            else:
                i = (k - rampa) % n
                q_nom, fase = q[i], i / n
            orden = R.a_grados_servo(q_nom)
            historial.append(orden)
            # Servo simulado: sigue la orden de hace 87 ms con un retardo de primer orden y el 92 % de amplitud.
            objetivo = np.array(R.BASE) + 0.92 * (np.array(historial[0]) - np.array(R.BASE))
            actual = actual + 0.6 * (objetivo - actual)
            valores = sensores_simulados(actual, self.cal)
            self._publicar(proc.cuadro(k * dt, k, fase, orden, orden, valores))
            espera = t0 + (k + 1) * dt - time.time()
            if espera > 0:
                time.sleep(espera)
        with self.lock:
            self.estado.update(activo=False, mensaje=motivo)

    # ══ SECCIÓN panel-robot · Caminata en el robot físico ══
    # 30-nov-2026: la caminata se lanza con grabar_caminata.py (graba las 5 cámaras) y, dentro, el ejecutor
    # diagnostico/politica_t1_fija.py, que corre ejecutar_politica_robot.py con la tibia 1 fija en 40° y la
    # coxa 2 fija en su base. Antes se suelta el sostén de la tibia 1 (ocupa el puerto del Arduino) y al terminar
    # se vuelve a poner, sin pasar por 100°. Se lee en vivo el CSV que escribe el ejecutor (una fila por cada
    # orden S y respuesta R) y su salida de texto se muestra en la página.
    def _robot(self, mid, modo, duracion):
        m = next(x for x in MARCHAS if x["id"] == mid)
        nombre = nombre_grabacion(m, modo, duracion)
        csv_ruta = CAMARAS / "grabaciones" / nombre / "caminata.csv"
        args = argumentos_robot(m, modo, duracion) + ["--puerto", self.serie]
        with self.lock:
            self.estado["mensaje"] = "Soltando el sostén de la tibia 1…"
        soltar_tibia1()
        entorno = {**os.environ, "T1": str(TIBIA1_FIJA_DEG), "C2_FIJA": "1", "DISPLAY": os.environ.get("DISPLAY", ":1")}
        proceso = subprocess.Popen(
            ["python3", "-u", str(CAMARAS / "grabar_caminata.py"), "--nombre", nombre,
             "--dispositivo", CAMARA_HP, "--ejecutor", str(CAMARAS / "diagnostico/politica_t1_fija.py"), "--", *args],
            cwd=CAMARAS, env=entorno, stdout=subprocess.PIPE, stderr=subprocess.STDOUT, text=True, bufsize=1,
            preexec_fn=sigint_normal)
        with self.lock:
            self.proceso = proceso
            self.estado["registro"] = str(csv_ruta.relative_to(PRINCIPAL))
            self.estado["mensaje"] = "Arrancando las cámaras y el robot…"
        threading.Thread(target=self._leer_salida, args=(proceso,), daemon=True).start()
        lector = LectorRegistro(csv_ruta, parametros(m)[0], self.cal)
        avisado = forzado = False
        while proceso.poll() is None:
            for cuadro in lector.nuevos():
                if not avisado and not self.parar_ev.is_set():
                    avisado = True
                    with self.lock:
                        self.estado["mensaje"] = "Caminando en el robot (grabando con las cámaras)"
                self._publicar(cuadro)
            time.sleep(0.03)
            if self.parar_ev.is_set() and proceso.poll() is None and time.time() - self.t_parar > 4:
                # El ejecutor no respondió: se cierra a la fuerza; grabar_caminata.py sigue y cierra las cámaras.
                hijo = ejecutor_de(proceso.pid)
                if hijo and not forzado:
                    forzado = True
                    try:
                        os.kill(hijo, signal.SIGKILL)
                    except ProcessLookupError:
                        pass
            if self.parar_ev.is_set() and time.time() - self.t_parar > 60:
                proceso.kill()                  # grabar_caminata.py colgado al cerrar las cámaras
        for cuadro in lector.nuevos():
            self._publicar(cuadro)
        codigo = proceso.wait()
        with self.lock:
            self.estado["mensaje"] = "Volviendo a sostener la tibia 1 en 40°…"
        sostener_tibia1()
        salida = list(self.salida)
        detenida = next((l.split(":", 1)[1].strip() for l in reversed(salida) if l.startswith("CAMINATA DETENIDA")), None)
        if forzado:
            motivo = ("Parada forzada: el programa no respondió a PARAR en 4 s y se cerró. El firmware sostiene las "
                      "coxas al pasar 300 ms sin órdenes; revisa el robot.")
        elif self.parar_ev.is_set():
            motivo = "Parada con el botón PARAR."
        elif detenida:
            motivo = "La vigilancia detuvo la caminata: " + detenida
        elif codigo == 0 and "(caminata terminó con código 0)" in " ".join(salida[-3:]):
            motivo = "Caminata terminada y grabada."
        elif codigo == 0:
            motivo = "Grabación terminada: " + (salida[-1] if salida else "")
        else:
            motivo = f"El programa terminó con error ({codigo}): " + (salida[-1] if salida else "")
        motivo += f" Tibia 1 sostenida en {TIBIA1_FIJA_DEG}°. Video en {csv_ruta.parent.relative_to(PRINCIPAL)}."
        with self.lock:
            self.proceso = None
            self.estado.update(activo=False, mensaje=motivo)

    def _leer_salida(self, proceso):
        """Guarda lo que imprime ejecutar_politica_robot.py; los AVISO se muestran como mensaje de estado."""
        for linea in proceso.stdout:
            linea = linea.rstrip()
            if not linea:
                continue
            with self.lock:
                self.salida.append(linea)
                if linea.startswith("AVISO") or linea.startswith("Respuesta perdida"):
                    self.estado["mensaje"] = linea

    def desde(self, ultimo):
        """Cuadros posteriores a `ultimo`, el número del más reciente y el estado para la página."""
        with self.lock:
            estado = dict(self.estado, arduino=self.arduino(), serie=self.serie, salida=list(self.salida))
            return [c for j, c in self.cuadros if j > ultimo], self.indice, estado
    # ══ FIN DE SECCIÓN ══


CAMARA_HP = "/dev/v4l/by-id/usb-Quanta_HP_Wide_Vision_HD_Camera_0001-video-index0"
CTRL_TIBIA1 = Path("/tmp/tibia1_ctrl")
SOSTEN = CAMARAS / "diagnostico/tibia1_control.py"
PATRON_SOSTEN = r"^\S*python\S* (-\S+ )*\S*tibia1_control\.py"


def ejecutor_de(pid):
    """PID del ejecutor de la marcha (el programa que habla con el Arduino) lanzado por grabar_caminata.py."""
    r = subprocess.run(["pgrep", "-P", str(pid), "-f", "politica_t1_fija.py"], capture_output=True, text=True)
    return int(r.stdout.split()[0]) if r.stdout.split() else None


def soltar_tibia1(espera=10.0):
    """Termina el sostén de la tibia 1 (tibia1_control.py) sin moverla: «fin» hace que salga sin volver a 100°."""
    if subprocess.run(["pgrep", "-f", PATRON_SOSTEN], capture_output=True).returncode != 0:
        return
    CTRL_TIBIA1.write_text("fin\n")
    fin = time.time() + espera
    while time.time() < fin and subprocess.run(["pgrep", "-f", PATRON_SOSTEN], capture_output=True).returncode == 0:
        time.sleep(0.2)


def sostener_tibia1():
    """Vuelve a sostener la tibia 1 en su posición fija (arranca ya en 40°, sin pasar por 100°)."""
    CTRL_TIBIA1.write_text(f"{TIBIA1_FIJA_DEG} 0 2\n")
    d = CAMARAS / "grabaciones" / f"tibia1_control_{time.strftime('%Y%m%d_%H%M%S')}"
    d.mkdir(parents=True, exist_ok=True)
    subprocess.Popen([str(PRINCIPAL / ".venv-mujoco/bin/python"), str(SOSTEN), "--salida", str(d / "caminata.csv")],
                     cwd=SOSTEN.parent, start_new_session=True, stdin=subprocess.DEVNULL,
                     stdout=open(d / "sosten.log", "w"), stderr=subprocess.STDOUT)


def sigint_normal():
    """En el proceso hijo: Ctrl+C con su efecto normal. Si el panel se lanzó en segundo plano, el hijo hereda
    SIGINT ignorado, Python no levanta KeyboardInterrupt y PARAR no saldría por el `finally` que envía X."""
    signal.signal(signal.SIGINT, signal.SIG_DFL)


# ══ SECCIÓN panel-lector · Lectura en vivo del registro de la caminata ══
# El CSV se escribe línea a línea; aquí se leen las filas nuevas (la última puede estar a medias) y cada
# una pasa por el mismo Procesador que la simulación. Las referencias de los sensores salen del .config.json.
class LectorRegistro:
    """Lee el CSV de la caminata a medida que se escribe y lo convierte en cuadros."""

    def __init__(self, ruta, dt, cal):
        self.ruta, self.dt, self.cal = ruta, dt, cal
        self.f, self.cab, self.proc, self.resto = None, None, None, ""

    def nuevos(self):
        """Cuadros de las filas completas que llegaron desde la última llamada."""
        if self.f is None:
            if not self.ruta.exists():
                return []
            self.f = self.ruta.open(newline="")
        if self.proc is None:
            try:
                ref = json.loads(self.ruta.with_suffix(".config.json").read_text())["referencias_sensores"]
            except (OSError, ValueError, KeyError):
                return []
            self.proc = Procesador(ref, self.dt, self.cal, tibia1_fija=True)   # robot: tibia 1 fija (30-nov)
        lineas = (self.resto + self.f.read()).split("\n")
        self.resto = lineas.pop()               # línea incompleta: se completa en la próxima lectura
        cuadros = []
        for linea in lineas:
            fila = next(csv.reader([linea]), None)
            if not fila:
                continue
            if self.cab is None:
                self.cab = fila
                continue
            d = dict(zip(self.cab, fila))
            try:
                orden = [int(d[f"orden_{i}"]) for i in range(12)]
                nominal = [int(d[f"nominal_{i}"]) for i in range(12)]
                valores = {n: int(d[n]) for n in R.SENSORES if n in d}
                cuadros.append(self.proc.cuadro(float(d["t"]), int(d["paso"]), float(d["fase"]), orden, nominal,
                                                valores))
            except (ValueError, KeyError):
                pass
        return cuadros
# ══ FIN DE SECCIÓN ══
