#!/usr/bin/env python3
"""Panel de control web del Nova Spot Micro: elegir la marcha y caminar, simulado o en el robot.

Sirve una página en http://<PC>:8080 con cuatro pestañas:
- Caminar: marcha (gateo, paso, trote, carrera, galope, pace), modo (nominal o PPO), duración y destino.
  · Simulado: no abre el puerto serie; la marcha nominal pasa por el mismo cálculo que en el robot y los
    sensores se fabrican con la calibración inversa.
  · Robot: lanza ejecutar_politica_robot.py, que habla con el Arduino Uno por USB, y lee en vivo su CSV.
    PARAR le envía Ctrl+C: sale por su `finally`, que manda X, y el firmware sostiene las coxas.
- Sensores: la comunicación con el Arduino (líneas S y R) y cada sensor y potenciómetro; los que faltan o no
  siguen la orden se estiman como si funcionaran.
- Cámaras: imágenes que deja grabar_caminata.py o una cámara USB de este PC en directo.
- Código: cada sección del código comentada, para explicar la caminata; se puede abrir en el editor.

Uso:  .venv-mujoco/bin/python 08_Interfaz_grafica/panel_web/servidor_panel.py [--puerto 8080] [--serie /dev/ttyACM0] [--vivo DIR]
"""
from __future__ import annotations

import argparse
import json
import random
import socket
import time
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
from urllib.parse import unquote, urlparse

import codigo
from camaras import Camaras
from caminata import Caminata
from comun import DURACION_MAX_S, HERE, MARCHAS, RAIZ, comando, parametros, patron, trayectoria

ESTATICO = HERE / "static"


# ══ SECCIÓN panel-http · Rutas del servidor web ══
# GET  /api/marchas, /api/estado, /api/eventos (flujo de cuadros en vivo), /api/camaras, /api/camara/...,
#      /api/encuadre, /api/encuadre/<cámara>/vivo y /referencia, /api/codigo y /api/codigo/<id>.
# POST /api/caminar, /api/parar, /api/encuadre/<cámara>/referencia (guardar la foto de referencia) y
#      /api/abrir (abrir una sección en el editor, solo desde este PC).
def crear_manejador(caminata, catalogo, camaras, secciones):
    indice_codigo = codigo.indice(secciones)

    class Manejador(BaseHTTPRequestHandler):
        """Atiende cada petición del navegador (un hilo por petición: ThreadingHTTPServer)."""

        def log_message(self, *a):
            pass                          # sin una línea en la terminal por cada petición

        def _enviar(self, cuerpo, tipo, codigo_http=200):
            """Respuesta completa con su tipo; sin caché para ver siempre lo último."""
            self.send_response(codigo_http)
            self.send_header("Content-Type", tipo)
            self.send_header("Content-Length", str(len(cuerpo)))
            self.send_header("Cache-Control", "no-store")
            self.end_headers()
            self.wfile.write(cuerpo)

        def _json(self, datos, codigo_http=200):
            """Respuesta JSON (con tildes tal cual, sin escapar)."""
            self._enviar(json.dumps(datos, ensure_ascii=False).encode(), "application/json; charset=utf-8",
                         codigo_http)

        def _local(self):
            """¿La petición viene del propio PC? (abrir el editor solo se permite desde aquí)."""
            return self.client_address[0] in ("127.0.0.1", "::1", "::ffff:127.0.0.1")

        def do_GET(self):
            """Página, datos y flujos: cada ruta GET de la sección «Rutas del servidor web»."""
            ruta = unquote(urlparse(self.path).path)
            if ruta in ("/", "/index.html"):
                self._enviar((ESTATICO / "index.html").read_bytes(), "text/html; charset=utf-8")
            elif ruta == "/api/marchas":
                self._json({"marchas": catalogo, "local": self._local()})
            elif ruta == "/api/estado":
                self._json(caminata.desde(10**12)[2])
            elif ruta == "/api/eventos":
                self._eventos()
            elif ruta == "/api/camaras":
                self._json(camaras.lista())
            elif ruta.startswith("/api/camara/vivo/"):
                img = camaras.imagen_vivo(ruta.rsplit("/", 1)[1])
                self._enviar(img, "image/jpeg") if img else self.send_error(404)
            elif ruta.startswith("/api/camara/directa/"):
                dev_id = ruta.rsplit("/", 1)[1]
                self._mjpeg(lambda escribir: camaras.directa(dev_id, escribir))
            elif ruta == "/api/encuadre":
                self._json(camaras.lista_encuadre())
            elif ruta.startswith("/api/encuadre/") and ruta.endswith("/vivo"):
                cam_id = ruta.split("/")[3]
                self._mjpeg(lambda escribir: camaras.encuadrar(cam_id, escribir))
            elif ruta.startswith("/api/encuadre/") and ruta.endswith("/referencia"):
                img = camaras.referencia(ruta.split("/")[3])
                self._enviar(img, "image/jpeg") if img else self.send_error(404)
            elif ruta == "/api/codigo":
                self._json({"grupos": indice_codigo, "local": self._local()})
            elif ruta.startswith("/api/codigo/"):
                s = secciones.get(ruta.rsplit("/", 1)[1])
                if not s:
                    return self.send_error(404)
                self._json({"id": s["id"], "titulo": s["titulo"], "explicacion": s["explicacion"],
                            "archivo": str(s["archivo"].relative_to(RAIZ)), "tramos": s["tramos"]})
            else:
                self.send_error(404)

        def _eventos(self):
            """Server-sent events: cada 50 ms, los cuadros nuevos de la caminata y su estado."""
            self.send_response(200)
            self.send_header("Content-Type", "text/event-stream")
            self.send_header("Cache-Control", "no-cache")
            self.end_headers()
            ultimo = caminata.desde(10**12)[1]
            try:
                while True:
                    cuadros, ultimo, estado = caminata.desde(ultimo)
                    msg = json.dumps({"cuadros": cuadros, "estado": estado}, ensure_ascii=False)
                    self.wfile.write(f"data: {msg}\n\n".encode())
                    self.wfile.flush()
                    time.sleep(0.05)
            except (BrokenPipeError, ConnectionResetError):
                pass

        def _mjpeg(self, transmitir):
            """MJPEG: las cabeceras se envían con la primera imagen, para poder responder un error antes."""
            empezado = []

            def escribir(jpeg):
                # Cada imagen va como una parte del multipart, separada por «--cuadro».
                if not empezado:
                    self.send_response(200)
                    self.send_header("Content-Type", "multipart/x-mixed-replace; boundary=cuadro")
                    self.send_header("Cache-Control", "no-store")
                    self.end_headers()
                    empezado.append(True)
                self.wfile.write(b"--cuadro\r\nContent-Type: image/jpeg\r\nContent-Length: "
                                 + str(len(jpeg)).encode() + b"\r\n\r\n" + jpeg + b"\r\n")

            error = transmitir(escribir)
            if error and not empezado:
                self._enviar(error.encode(), "text/plain; charset=utf-8", 409)

        def do_POST(self):
            """Acciones: caminar, parar y abrir una sección en el editor."""
            largo = int(self.headers.get("Content-Length", 0) or 0)
            try:
                datos = json.loads(self.rfile.read(largo) or b"{}")
            except json.JSONDecodeError:
                return self._json({"error": "JSON no válido"}, 400)
            ruta = urlparse(self.path).path
            if ruta == "/api/parar":
                caminata.parar()
                return self._json({"ok": True})
            if ruta.startswith("/api/encuadre/") and ruta.endswith("/referencia"):
                ok, msg = camaras.guardar_referencia(ruta.split("/")[3])
                return self._json({"ok": ok, "mensaje": msg}, 200 if ok else 409)
            if ruta == "/api/abrir":
                s = secciones.get(datos.get("id"))
                if not s:
                    return self._json({"error": "Sección desconocida"}, 404)
                if not self._local():
                    return self._json({"error": "Solo se puede abrir el editor desde el propio PC"}, 403)
                ok, msg = codigo.abrir(s)
                return self._json({"ok": ok, "mensaje": msg}, 200 if ok else 500)
            if ruta == "/api/caminar":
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
    """IP de este PC en la red local, para abrir el panel desde el celular (no envía nada)."""
    try:
        with socket.socket(socket.AF_INET, socket.SOCK_DGRAM) as s:
            s.connect(("10.255.255.255", 1))
            return s.getsockname()[0]
    except OSError:
        return "127.0.0.1"


# ══ SECCIÓN panel-arranque · Arranque del servidor ══
# Genera una vez el ciclo nominal de cada marcha (con los parámetros de su política) y el catálogo que ve la
# página; al cerrar con Ctrl+C, una caminata en curso sale por su `finally` (envía X).
def main():
    p = argparse.ArgumentParser(description=__doc__.split("\n")[0])
    p.add_argument("--puerto", type=int, default=8080)
    p.add_argument("--host", default="0.0.0.0", help="0.0.0.0 para abrirlo también desde el celular")
    p.add_argument("--serie", default="/dev/ttyACM0", help="puerto del Arduino Uno")
    p.add_argument("--vivo", type=Path, default=RAIZ / "07_Robot_real/camaras/vivo",
                   help="carpeta donde grabar_caminata.py deja las imágenes en vivo")
    a = p.parse_args()

    ciclos, catalogo = {}, []
    for m in MARCHAS:
        dt, q, tibia = trayectoria(m)
        ciclos[m["id"]] = (dt, q, tibia)
        _, par = parametros(m)
        catalogo.append({**m, "ciclo_s": round(len(q) * dt, 2), "dt": dt, "parametros": par,
                         "patron": patron(tibia),
                         "comando_ppo": comando(m, "ppo", 20), "comando_nominal": comando(m, "nominal", 20)})
    caminata = Caminata(ciclos, a.serie)
    camaras = Camaras(a.vivo, a.vivo.parent / "encuadre")
    secciones = codigo.cargar()
    servidor = ThreadingHTTPServer((a.host, a.puerto), crear_manejador(caminata, catalogo, camaras, secciones))
    servidor.daemon_threads = True
    print(f"Panel en http://localhost:{a.puerto}  (celular en la misma red: http://{ip_local()}:{a.puerto})")
    print(f"Arduino en {a.serie}: {'conectado' if caminata.arduino() else 'no conectado'}. Ctrl+C para salir.")
    try:
        servidor.serve_forever()
    except KeyboardInterrupt:
        caminata.parar()
        if caminata.hilo:
            caminata.hilo.join(timeout=6)
# ══ FIN DE SECCIÓN ══


if __name__ == "__main__":
    random.seed(0)
    main()
