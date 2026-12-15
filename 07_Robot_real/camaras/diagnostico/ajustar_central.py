#!/usr/bin/env python3
"""Busca el ángulo de servo de cada articulación que reproduce la posición central acomodada a mano
(posicion_central_20261130.json), usando su potenciómetro (30-nov-2026).
Modo '+' del firmware del 19-nov con la variante de coxas en 0 mientras ajusta; al final restaura la 4
y sostiene la postura hasta 10 minutos (o hasta crear el archivo .parar)."""
import json, os, sys, time
from pathlib import Path
import numpy as np

AQUI = Path(__file__).resolve().parent
sys.path.insert(0, str(AQUI.parents[2] / "06_Aprendizaje_PPO" / "entrenamiento_real_20261016"))
import ejecutar_politica_robot as R  # noqa: E402

META = json.loads((AQUI / "posicion_central_20261130.json").read_text())["canales"]
# nombre, índice del servo, posición del dato en la respuesta R (tras «R,ms»), canal del multiplexor
ART = [("coxa1", 0, 9, "C0"), ("coxa2", 1, 3, "C1"), ("coxa3", 2, 4, "C3"), ("coxa4", 3, 5, "C2"),
       ("femur1", 4, 10, "C8"), ("femur2", 5, 0, "C5"), ("femur3", 6, 2, "C9"), ("femur4", 7, 1, "C6"),
       ("tibia3", 10, 7, "C11"), ("tibia4", 11, 6, "C10")]
LIM = {0: (105, 170), 1: (10, 85), 2: (25, 70), 3: (60, 105), 4: (65, 140), 5: (55, 135), 6: (55, 145),
       7: (55, 135), 10: (55, 145), 11: (130, 175)}
res_path, parar = AQUI / "ajuste_central_20261130.json", AQUI / "ajuste_central.parar"
parar.unlink(missing_ok=True)

fd = R.abrir("/dev/ttyACM0"); lec = R.Lector(fd)


def lee_hasta(prefijo, t=8.0):
    fin = time.time() + t
    while time.time() < fin:
        l = lec.linea(timeout=1.0)
        if l and l.startswith(prefijo):
            return l
    return None


time.sleep(3.0); os.read(fd, 4096)
os.write(fd, b"?"); e = lee_hasta("ENC_MALOS"); print(e, flush=True)
if not e or "PCA=OK" not in e:
    sys.exit("PCA sin respuesta: no muevo nada")
os.write(fd, b"*0"); print(lee_hasta("VARIANTE"), flush=True)
os.write(fd, b"+")
if not lee_hasta("STREAM_LISTO"):
    os.write(fd, b"*4"); sys.exit("sin STREAM_LISTO")

g = list(R.BASE); fallos = 0


def medir(seg=0.6):
    """Sostiene la orden y devuelve la mediana de las respuestas."""
    global fallos
    filas, t = [], time.time()
    while time.time() - t < seg:
        os.write(fd, ("S," + ",".join(map(str, g)) + "\n").encode())
        l = lec.linea(timeout=0.3)
        if l and l.startswith("R,"):
            try:
                filas.append([float(x) for x in l.split(",")[2:]]); fallos = 0
            except ValueError:
                pass
        else:
            fallos += 1
        if fallos > 8:
            raise RuntimeError("el Uno dejó de responder")
        time.sleep(0.03)
    a = np.median(np.array([f[:11] for f in filas[len(filas) // 2:]]), axis=0)
    pots = a[[0, 1, 2, 3, 4, 5, 6, 7, 9, 10]]
    if np.ptp(pots) < 60:
        raise RuntimeError("todos los potenciómetros marcan igual: falla de alimentación o tierra")
    return a


def ir(i, valor):
    lo, hi = LIM[i]
    valor = int(np.clip(valor, lo, hi))
    while g[i] != valor:
        g[i] += max(-2, min(2, valor - g[i])); medir(0.12)


res = {}
try:
    medir(1.0)
    for nombre, i, pos, canal in ART:
        meta = META[canal]
        base = g[i]
        v0 = medir()[pos]
        paso = 6 if base + 6 <= LIM[i][1] else -6
        ir(i, base + paso); v1 = medir(0.9)[pos]
        k = (v1 - v0) / (g[i] - base) if g[i] != base else 0.0
        if abs(k) < 1.0 or abs(k) > 7.0:
            ir(i, base); res[nombre] = {"estado": "no responde o sensor dudoso", "pendiente": round(k, 2), "angulo": base}
            print(nombre, res[nombre], flush=True); continue
        mejor = (abs(meta - v1), g[i], v1)
        sin_mejora = 0
        for _ in range(30):
            v = medir()[pos]; err = meta - v
            if abs(err) < mejor[0] - 1:
                mejor, sin_mejora = (abs(err), g[i], v), 0
            else:
                sin_mejora += 1
            if abs(err) <= 6 or sin_mejora >= 6:
                break
            d = int(np.clip(round(err / k), -3, 3)) or int(np.sign(err / k))
            antes = g[i]; ir(i, g[i] + d)
            if g[i] == antes:
                break                                   # tope
        ir(i, mejor[1]); v = medir(0.8)[pos]
        res[nombre] = {"estado": "llegó" if abs(meta - v) <= 10 else "no alcanzó", "angulo": g[i], "base_anterior": base,
                       "meta": meta, "leido": int(v), "pendiente": round(float(k), 2)}
        print(nombre, res[nombre], flush=True)
    res_path.write_text(json.dumps({"fecha": time.strftime("%Y-%m-%d %H:%M"), "angulos_por_indice": g, "detalle": res}, indent=1))
    print("ANGULOS", g, flush=True)
    print("LISTO_SOSTENIENDO", flush=True)
    t = time.time()
    while time.time() - t < 600 and not parar.exists():
        medir(0.5)
finally:
    os.write(fd, b"X\n"); time.sleep(0.4); os.read(fd, 4096)
    os.write(fd, b"*4"); print(lee_hasta("VARIANTE", 4), flush=True)
    os.close(fd); print("FIN", flush=True)
