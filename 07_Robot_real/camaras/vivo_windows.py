#!/usr/bin/env python3
"""Mantiene en vivo la cámara de abajo (PC con Windows) entre caminatas (30-nov-2026).

vista_vivo.py solo se actualiza mientras grabar_caminata.py graba; entre caminatas la imagen quedaba congelada.
Este programa pide por SSH a pc-windows un flujo MJPEG (2 imágenes/s) y escribe vivo/windows.jpg. Usa una copia
del ffmpeg llamada ffmpeg_vivo.exe para poder cerrarla sin tocar el ffmpeg de la grabación. Si arranca
grabar_caminata.py, suelta la cámara enseguida y vuelve cuando la grabación termina.
Uso: python3 vivo_windows.py        (parar: pkill -f "[v]ivo_windows.py")
"""
import os
import subprocess
import time
from pathlib import Path

VIVO = Path(__file__).resolve().parent / "vivo"
FF = (r"C:\Users\rapio\AppData\Local\Microsoft\WinGet\Packages\Gyan.FFmpeg_Microsoft.Winget.Source_8wekyb3d8bbwe"
      r"\ffmpeg-9.0.2-full_build\bin\ffmpeg_vivo.exe")
REMOTO = ('"' + FF + '" -hide_banner -loglevel error -f dshow -video_size 1280x720 -framerate 30 -vcodec mjpeg '
          '-i video="HP Wide Vision HD Camera" -vf fps=2,scale=960:-1 -f image2pipe -vcodec mjpeg -q:v 6 -')
SSH = ["ssh", "-o", "BatchMode=yes", "-o", "ServerAliveInterval=5", "pc-windows"]


def grabando():
    # Solo el programa de Python, no un shell cuya línea de órdenes lo nombre.
    patron = r"^\S*python\S* (-\S+ )*\S*grabar_caminata\.py"
    return subprocess.run(["pgrep", "-f", patron], capture_output=True).returncode == 0


def soltar(p):
    if p and p.poll() is None:
        p.kill()
    try:
        subprocess.run(SSH + ["taskkill /IM ffmpeg_vivo.exe /F"], capture_output=True, timeout=15)
    except subprocess.TimeoutExpired:
        pass


def main():
    VIVO.mkdir(exist_ok=True)
    while True:
        if grabando():
            time.sleep(1.0)
            continue
        p = subprocess.Popen(SSH + [REMOTO], stdout=subprocess.PIPE, stderr=subprocess.DEVNULL, bufsize=0)
        os.set_blocking(p.stdout.fileno(), False)
        buf = b""
        ultimo = time.time()
        while p.poll() is None:
            if grabando():
                break
            try:
                d = p.stdout.read(65536)
            except BlockingIOError:
                d = None
            if d:
                buf += d
                ultimo = time.time()
                while True:
                    a = buf.find(b"\xff\xd8")
                    b = buf.find(b"\xff\xd9", a + 2) if a >= 0 else -1
                    if a < 0 or b < 0:
                        break
                    tmp = VIVO / ".windows_vivo.jpg"
                    tmp.write_bytes(buf[a:b + 2])
                    os.replace(tmp, VIVO / "windows.jpg")
                    buf = buf[b + 2:]
            elif time.time() - ultimo > 10:      # el flujo se detuvo: reiniciar
                break
            else:
                time.sleep(0.05)
        soltar(p)
        time.sleep(1.0)


if __name__ == "__main__":
    main()
