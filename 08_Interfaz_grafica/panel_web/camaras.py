"""Cámaras en el panel: imágenes de la grabación, una cámara USB en directo y el encuadre de las 5 cámaras."""
from __future__ import annotations

import json
import shlex
import socket
import subprocess
import tempfile
import threading
import time
from pathlib import Path

# ══ SECCIÓN panel-camaras · Tres formas de ver las cámaras ══
# 1) Imágenes de la grabación: grabar_caminata.py guarda en 07_Robot_real/camaras/vivo/ una imagen de cada
#    cámara dos veces por segundo (las mismas que muestra vista_vivo.py). No abre ninguna cámara, así que no
#    estorba a la grabación.
# 2) Directa: el panel abre una cámara USB de este PC con ffmpeg y la envía como MJPEG (10 imágenes por
#    segundo). No se puede usar mientras grabar_caminata.py graba, porque la cámara queda ocupada.
# 3) Encuadre: las 5 cámaras del cuadrúpedo (también las remotas, por SSH) con el mismo formato con que se
#    graban, para colocarlas igual en cada sesión comparando con una foto de referencia.
CAMARAS_VIVO = [("1_hp_pc.jpg", "HP de este PC"), ("logitech.jpg", "Logitech"), ("general.jpg", "General Webcam"),
                ("portatil2.jpg", "Portátil 2"), ("windows.jpg", "PC Windows (abajo)")]   # como vista_vivo.py
EN_VIVO_S = 3.0          # una imagen más nueva que esto = la grabación está en curso
SSH = ["ssh", "-o", "BatchMode=yes", "-o", "ConnectTimeout=5", "-o", "ServerAliveInterval=5"]
VISTA_PREVIA = "-vf fps={fps},scale=640:-2 -c:v mjpeg -q:v 6 -f image2pipe -"    # 640 px, JPEG seguidos


# ══ SECCIÓN panel-encuadre-camaras · Las 5 cámaras del cuadrúpedo y cómo se abre cada una ══
# Las mismas cámaras, dispositivos y formatos que usa grabar_caminata.py, para que lo que se ve al encuadrar sea
# exactamente el campo de visión del video:
#   hp         HP de este PC, MJPEG 1280×720 (como la cámara principal de grabar_caminata.py)
#   logitech   y general: USB de este PC, con la «entrada» y los ajustes «previo» de camaras_extra.json
#   portatil2  HP del portátil 2 por SSH (alias pc2-camara, /dev/video0, MJPEG 1280×720)
#   windows    HP del PC Windows por SSH (alias pc-windows); misma entrada dshow que en camaras_extra.json
# Las locales envían 10 imágenes por segundo; las remotas 5, para no cargar la red.
def camaras_encuadre(cfg_extra: Path):
    extra = {c["nombre"]: c for c in json.loads(cfg_extra.read_text())["camaras"]} if cfg_extra.exists() else {}
    hp = Path("/dev/v4l/by-id/usb-Quanta_HP_Wide_Vision_HD_Camera_0001-video-index0")
    camaras = [{"id": "hp", "nombre": "HP de este PC", "donde": "USB de este PC",
                "dispositivo": str(hp) if hp.exists() else "/dev/video1",
                "entrada": ["-input_format", "mjpeg", "-video_size", "1280x720", "-framerate", "30"], "previo": []}]
    for nombre, titulo in (("logitech", "Logitech C170"), ("general", "General Webcam")):
        c = extra.get(nombre, {})
        camaras.append({"id": nombre, "nombre": titulo, "donde": "USB de este PC", "dispositivo": c.get("dispositivo"),
                        "entrada": c.get("entrada", []), "previo": c.get("previo", [])})
    camaras.append({"id": "portatil2", "nombre": "Portátil 2", "donde": "SSH a pc2-camara", "ssh": "pc2-camara",
                    "remoto": "exec ffmpeg -hide_banner -loglevel error -f v4l2 -input_format mjpeg "
                              "-video_size 1280x720 -framerate 30 -i /dev/video0 " + VISTA_PREVIA.format(fps=5)})
    w = extra.get("windows")
    if w and " -c:v " in w.get("remoto", ""):
        # La orden de grabación de Windows hasta la entrada (-i video=...), y en vez de grabar, la vista previa.
        entrada = w["remoto"].split(" -c:v ")[0].replace(" -y ", " ")
        camaras.append({"id": "windows", "nombre": "PC Windows (abajo)", "donde": f"SSH a {w['ssh']}", "ssh": w["ssh"],
                        "remoto": entrada + " " + VISTA_PREVIA.format(fps=5), "parar": w.get("parar")})
    return camaras


_hosts = {}


def ssh_responde(alias):
    """¿Acepta conexiones el SSH del PC remoto? Prueba el puerto 22 (1 s); no inicia sesión ni abre la cámara."""
    if alias not in _hosts:
        # HostName y Port reales del alias, tal como los resuelve ssh con ~/.ssh/config.
        try:
            conf = dict(l.split(" ", 1) for l in subprocess.run(["ssh", "-G", alias], capture_output=True, text=True,
                                                                  timeout=5).stdout.splitlines() if " " in l)
            _hosts[alias] = (conf.get("hostname", alias), int(conf.get("port", 22)))
        except (subprocess.SubprocessError, OSError, ValueError):
            return False
    try:
        with socket.create_connection(_hosts[alias], timeout=1):
            return True
    except OSError:
        return False


def orden_encuadre(c):
    """Programa que entrega la vista previa de la cámara c como JPEG seguidos por su salida."""
    if c.get("ssh"):
        return SSH + [c["ssh"], c["remoto"]]
    return ["ffmpeg", "-hide_banner", "-loglevel", "error", "-f", "v4l2", *c["entrada"], "-i", c["dispositivo"],
            *shlex.split(VISTA_PREVIA.format(fps=10))]
# ══ FIN DE SECCIÓN ══


class Camaras:
    """Lista las cámaras y entrega sus imágenes; recuerda qué transmisiones están abiertas."""

    def __init__(self, vivo: Path, encuadre_dir: Path):
        self.vivo = vivo                  # carpeta vivo/ de grabar_caminata.py
        self.encuadre_dir = encuadre_dir  # fotos de referencia del encuadre (una por cámara)
        self.lock = threading.Lock()
        self.ocupadas = set()             # transmisiones abiertas ahora (cada cámara una sola vez)
        self.ultimo = {}                  # clave -> (hora, último JPEG), para guardar la referencia
        self.errores = {}                 # clave -> último error, para mostrarlo en la página
        self.encuadre = camaras_encuadre(vivo.parent / "camaras_extra.json")

    def lista(self):
        """Cámaras de vivo/ con la antigüedad de su última imagen, si se está grabando y las cámaras USB."""
        vivo = []
        for archivo, titulo in CAMARAS_VIVO:
            f = self.vivo / archivo
            edad = time.time() - f.stat().st_mtime if f.exists() else None
            vivo.append({"archivo": archivo, "titulo": titulo, "edad_s": None if edad is None else round(edad, 1)})
        grabando = any(c["edad_s"] is not None and c["edad_s"] < EN_VIVO_S for c in vivo)
        return {"carpeta_vivo": str(self.vivo), "vivo": vivo, "grabando": grabando, "directas": self.directas()}

    @staticmethod
    def directas():
        """Cámaras USB de este PC: nombre legible de /dev/v4l/by-id y su /dev/videoN."""
        vistas, salida = set(), []
        por_id = Path("/dev/v4l/by-id")
        # Cada cámara USB crea dos nodos: index0 da la imagen e index1 son metadatos (no se puede abrir).
        if por_id.exists():
            vistas.update(e.resolve() for e in por_id.glob("*-video-index*"))
        for enlace in sorted(por_id.glob("*-video-index0")) if por_id.exists() else []:
            real = enlace.resolve()
            nombre = enlace.name.removeprefix("usb-").removesuffix("-video-index0").replace("_", " ")
            salida.append({"id": real.name, "nombre": f"{nombre} ({real.name})", "ruta": str(real)})
        for dev in sorted(Path("/dev").glob("video*")):
            if dev not in vistas and dev.name[5:].isdigit() and not any(s["id"] == dev.name for s in salida):
                salida.append({"id": dev.name, "nombre": dev.name, "ruta": str(dev)})
        return salida

    def imagen_vivo(self, archivo):
        """Bytes de la última imagen de una cámara de vivo/ (solo nombres conocidos, nunca rutas libres)."""
        if archivo not in {a for a, _ in CAMARAS_VIVO}:
            return None
        f = self.vivo / archivo
        return f.read_bytes() if f.exists() else None

    # ══ SECCIÓN panel-camara-directa · Transmitir una cámara (MJPEG) ══
    # Un programa (ffmpeg local, o ssh que ejecuta ffmpeg en otro PC) entrega JPEG seguidos por su salida;
    # cada JPEG va de FF D8 a FF D9. El navegador los recibe como multipart/x-mixed-replace y los muestra como
    # video. Al cerrar la página se cierra el programa (y en Windows se detiene su ffmpeg).
    def directa(self, dev_id, escribir):
        """Envía la cámara USB dev_id con escribir(jpeg) hasta que el navegador cierre. Devuelve un error o None."""
        cam = next((c for c in self.directas() if c["id"] == dev_id), None)
        if cam is None:
            return "Cámara desconocida"
        orden = ["ffmpeg", "-hide_banner", "-loglevel", "error", "-f", "v4l2", "-i", cam["ruta"],
                 "-vf", "scale=640:-2", "-r", "10", "-q:v", "6", "-f", "mjpeg", "pipe:1"]
        return self._transmitir(dev_id, orden, escribir)

    def _transmitir(self, clave, orden, escribir, al_cerrar=None):
        if self.lista()["grabando"]:
            return "grabar_caminata.py está grabando: las cámaras están ocupadas"
        with self.lock:
            if clave in self.ocupadas:
                return "Esa cámara ya se está mostrando en otra ventana"
            self.ocupadas.add(clave)
            self.errores.pop(clave, None)
        errores = tempfile.TemporaryFile()        # lo que el programa diga al fallar (sin llenar una tubería)
        proc = subprocess.Popen(orden, stdin=subprocess.DEVNULL, stdout=subprocess.PIPE, stderr=errores)
        buf, enviadas = b"", 0
        try:
            while True:
                trozo = proc.stdout.read1(65536)
                if not trozo:
                    proc.wait()
                    errores.seek(0)
                    detalle = errores.read().decode(errors="replace").strip().splitlines()
                    msg = "La cámara no entrega imágenes" + (f": {detalle[-1]}" if detalle else
                                                            " (¿ocupada, desconectada o el PC apagado?)")
                    with self.lock:
                        self.errores[clave] = msg
                    return msg if not enviadas else None
                buf += trozo
                while True:
                    ini = buf.find(b"\xff\xd8")
                    fin = buf.find(b"\xff\xd9", ini + 2)
                    if ini < 0 or fin < 0:
                        break
                    jpeg = buf[ini:fin + 2]
                    with self.lock:
                        self.ultimo[clave] = (time.time(), jpeg)
                    escribir(jpeg)
                    enviadas += 1
                    buf = buf[fin + 2:]
                if len(buf) > 4_000_000:          # basura sin marcas JPEG: se descarta
                    buf = b""
        except (BrokenPipeError, ConnectionResetError):
            return None
        finally:
            proc.kill()
            proc.wait()
            errores.close()
            if al_cerrar:
                al_cerrar()
            with self.lock:
                self.ocupadas.discard(clave)

    # ══ SECCIÓN panel-encuadre · Encuadrar y guardar la foto de referencia ══
    # La referencia es la última imagen recibida de esa cámara (como mucho de hace 5 s) y se guarda en
    # 07_Robot_real/camaras/encuadre/<cámara>.jpg; referencias.json anota cuándo. En la página se superpone
    # con transparencia sobre la imagen en vivo: si coinciden, la cámara está en el mismo lugar que ese día.
    def lista_encuadre(self):
        refs = self._referencias()
        with self.lock:
            errores = dict(self.errores)
            abiertas = set(self.ocupadas)
        salida = []
        for c in self.encuadre:
            if c.get("ssh"):
                conectada = "enc:" + c["id"] in abiertas or ssh_responde(c["ssh"])
            else:
                conectada = bool(c.get("dispositivo")) and Path(c["dispositivo"]).exists()
            salida.append({"id": c["id"], "nombre": c["nombre"], "donde": c["donde"], "conectada": conectada,
                           "referencia": refs.get(c["id"]), "error": errores.get("enc:" + c["id"])})
        return {"camaras": salida, "grabando": self.lista()["grabando"], "carpeta": str(self.encuadre_dir)}

    def encuadrar(self, cam_id, escribir):
        """Transmite una de las 5 cámaras con su formato de grabación. Devuelve un error o None."""
        c = next((x for x in self.encuadre if x["id"] == cam_id), None)
        if c is None:
            return "Cámara desconocida"
        if not c.get("ssh"):
            if not c.get("dispositivo") or not Path(c["dispositivo"]).exists():
                msg = f"No está conectada ({c.get('dispositivo') or 'sin dispositivo en camaras_extra.json'})"
                with self.lock:
                    self.errores["enc:" + cam_id] = msg
                return msg
            for ajuste in c["previo"]:      # los mismos ajustes que aplica grabar_caminata.py antes de grabar
                subprocess.run(["v4l2-ctl", "-d", c["dispositivo"], "-c", ajuste], capture_output=True)
        parar = None
        if c.get("parar"):
            # Windows no cierra su ffmpeg al cortar el SSH: se detiene con la orden «parar» de camaras_extra.json.
            parar = lambda: subprocess.run(SSH + [c["ssh"], c["parar"]], capture_output=True, timeout=20)  # noqa: E731
        return self._transmitir("enc:" + cam_id, orden_encuadre(c), escribir, parar)

    def guardar_referencia(self, cam_id):
        if not any(c["id"] == cam_id for c in self.encuadre):
            return False, "Cámara desconocida"
        with self.lock:
            hora, jpeg = self.ultimo.get("enc:" + cam_id, (0.0, None))
        if jpeg is None or time.time() - hora > 5:
            return False, "Primero mira la cámara en vivo"
        self.encuadre_dir.mkdir(parents=True, exist_ok=True)
        (self.encuadre_dir / f"{cam_id}.jpg").write_bytes(jpeg)
        refs = self._referencias()
        refs[cam_id] = time.strftime("%Y-%m-%d %H:%M")
        (self.encuadre_dir / "referencias.json").write_text(json.dumps(refs, indent=2, ensure_ascii=False))
        return True, refs[cam_id]

    def referencia(self, cam_id):
        """Bytes de la foto de referencia de una cámara (solo ids conocidos)."""
        if not any(c["id"] == cam_id for c in self.encuadre):
            return None
        f = self.encuadre_dir / f"{cam_id}.jpg"
        return f.read_bytes() if f.exists() else None

    def _referencias(self):
        f = self.encuadre_dir / "referencias.json"
        try:
            return json.loads(f.read_text()) if f.exists() else {}
        except ValueError:
            return {}
    # ══ FIN DE SECCIÓN ══
