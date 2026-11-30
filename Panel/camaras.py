"""Cámaras en el panel: las imágenes que deja grabar_caminata.py o una cámara USB de este PC en directo."""
from __future__ import annotations

import subprocess
import threading
import time
from pathlib import Path

# ══ SECCIÓN panel-camaras · Dos formas de ver las cámaras ══
# 1) Imágenes de la grabación: grabar_caminata.py guarda en Experimentos/camaras/vivo/ una imagen de cada
#    cámara dos veces por segundo (las mismas que muestra vista_vivo.py). No abre ninguna cámara, así que no
#    estorba a la grabación.
# 2) Directa: el panel abre una cámara USB de este PC con ffmpeg y la envía como MJPEG (10 imágenes por
#    segundo). No se puede usar mientras grabar_caminata.py graba, porque la cámara queda ocupada.
CAMARAS_VIVO = [("1_hp_pc.jpg", "HP de este PC"), ("logitech.jpg", "Logitech"), ("general.jpg", "General Webcam"),
                ("portatil2.jpg", "Portátil 2"), ("windows.jpg", "PC Windows (abajo)")]   # como vista_vivo.py
EN_VIVO_S = 3.0          # una imagen más nueva que esto = la grabación está en curso


class Camaras:
    """Lista las cámaras y entrega sus imágenes; recuerda qué cámaras directas se están mostrando."""

    def __init__(self, vivo: Path):
        self.vivo = vivo                  # carpeta vivo/ de grabar_caminata.py
        self.lock = threading.Lock()
        self.ocupadas = set()             # cámaras directas abiertas ahora (una sola vez cada una)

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
        for enlace in sorted(por_id.glob("*-video-index0")) if por_id.exists() else []:
            real = enlace.resolve()
            vistas.add(real)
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

    # ══ SECCIÓN panel-camara-directa · Cámara USB en directo (MJPEG) ══
    # ffmpeg lee la cámara (v4l2), la reduce a 640 px y entrega JPEG seguidos por su salida; cada JPEG va de
    # FF D8 a FF D9. El navegador los recibe como multipart/x-mixed-replace y los muestra como video.
    def directa(self, dev_id, escribir):
        """Envía la cámara dev_id con escribir(jpeg) hasta que el navegador cierre. Devuelve un error o None."""
        cam = next((c for c in self.directas() if c["id"] == dev_id), None)
        if cam is None:
            return "Cámara desconocida"
        if self.lista()["grabando"]:
            return "grabar_caminata.py está grabando: usa las imágenes de la grabación"
        with self.lock:
            if dev_id in self.ocupadas:
                return "Esa cámara ya se está mostrando en otra ventana"
            self.ocupadas.add(dev_id)
        proc = subprocess.Popen(["ffmpeg", "-hide_banner", "-loglevel", "error", "-f", "v4l2", "-i", cam["ruta"],
                                 "-vf", "scale=640:-2", "-r", "10", "-q:v", "6", "-f", "mjpeg", "pipe:1"],
                                stdout=subprocess.PIPE, stderr=subprocess.DEVNULL)
        buf = b""
        try:
            while True:
                trozo = proc.stdout.read1(65536) if hasattr(proc.stdout, "read1") else proc.stdout.read(4096)
                if not trozo:
                    return "La cámara no entrega imágenes (¿ocupada o desconectada?)"
                buf += trozo
                while True:
                    ini = buf.find(b"\xff\xd8")
                    fin = buf.find(b"\xff\xd9", ini + 2)
                    if ini < 0 or fin < 0:
                        break
                    escribir(buf[ini:fin + 2])
                    buf = buf[fin + 2:]
        except (BrokenPipeError, ConnectionResetError):
            return None
        finally:
            proc.kill()
            proc.wait()
            with self.lock:
                self.ocupadas.discard(dev_id)
    # ══ FIN DE SECCIÓN ══
