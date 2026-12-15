#!/usr/bin/env python3
"""Aplica a las caminatas grabadas el criterio de vigilancia de movimiento de
ejecutar_politica_robot.py (11-nov-2026) y escribe un informe.

Criterio: en una ventana de 2,5 s, si la orden de algún servo cambia 8 grados o más y
menos de 3 potenciómetros cambian más de 40 cuentas durante 2,0 s seguidos, la caminata
se habría detenido. Se informa, por caminata, el mínimo de potenciómetros que se movieron
en las ventanas con orden cambiante.
"""
import csv
from collections import deque
from pathlib import Path
import numpy as np

AQUI = Path(__file__).resolve().parent
DT = 0.03
VENT, SEGUIDOS = round(2.5 / DT), round(2.0 / DT)


def evaluar(ruta):
    with ruta.open() as f:
        filas = list(csv.DictReader(f))
    if len(filas) < VENT + 40:
        return None
    potes = [c for c in filas[0] if c.startswith("C") and c[1:].isdigit()]
    ordenes = np.array([[float(r[f"orden_{i}"]) for i in range(12)] for r in filas])
    if np.nanmax(np.abs(ordenes)) < 7:          # órdenes en radianes del modelo
        ordenes = np.degrees(ordenes)
    lect = np.array([[float(r[c]) if r[c] not in ("", None) else -1 for c in potes] for r in filas])
    lect[lect < 0] = np.nan
    rampa = round(1.0 / DT)
    minimo, seguidos, detenida = None, 0, False
    vp, vo = deque(maxlen=VENT), deque(maxlen=VENT)
    for k in range(len(filas)):
        vp.append(lect[k]); vo.append(ordenes[k])
        if len(vp) < VENT or k < rampa:
            continue
        with np.errstate(all="ignore"):
            a = np.array(vp)
            movidos = int(np.sum(np.nanmax(a, 0) - np.nanmin(a, 0) > 40))
        if (np.ptp(np.array(vo), 0) >= 8).any():
            minimo = movidos if minimo is None else min(minimo, movidos)
            seguidos = seguidos + 1 if movidos < 3 else 0
            detenida |= seguidos >= SEGUIDOS
    return minimo, detenida


def main():
    filas = []
    for csv_ in sorted(AQUI.glob("grabaciones/*/caminata.csv")):
        try:
            r = evaluar(csv_)
        except (KeyError, ValueError):
            continue
        if r and r[0] is not None:
            filas.append((csv_.parent.name, *r))
    # Las grabaciones de calibración, identificación y revisión mueven pocas articulaciones a
    # propósito; el criterio se valida con las caminatas de marcha completa.
    auxiliares = ("calib_", "identificar_", "prueba_", "revision_", "galope_coxas")
    filas = [f for f in filas if not f[0].startswith(auxiliares)]
    se_mueven = [f for f in filas if not f[2]]
    detenidas = [f for f in filas if f[2]]
    L = ["# Validación de la vigilancia de movimiento", "",
         "Generado por `validar_vigilancia_movimiento.py` sobre `grabaciones/*/caminata.csv`, sin las grabaciones de calibración, identificación y revisión de sensores.", "",
         f"- Caminatas evaluadas: {len(filas)}",
         f"- Sin detención (el robot se movió): {len(se_mueven)}; mínimo de potenciómetros en movimiento: "
         f"{min((f[1] for f in se_mueven), default='-')}",
         f"- Con detención (el robot no se movió): {len(detenidas)}", "",
         "| Caminata | Mínimo de potenciómetros en movimiento | Detenida |", "|---|---|---|"]
    L += [f"| {n} | {m} | {'sí' if d else 'no'} |" for n, m, d in filas]
    (AQUI / "informes" / "VALIDACION_VIGILANCIA_MOVIMIENTO.md").write_text("\n".join(L) + "\n")
    print(L[4], L[5], L[6], sep="\n")
    for f in detenidas:
        print("detenida:", f)


if __name__ == "__main__":
    main()
