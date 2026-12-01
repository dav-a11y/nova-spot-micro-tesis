#!/usr/bin/env python3
"""Dice qué articulaciones respondieron en una grabación de mover_una_por_una.py (30-nov-2026)."""
import csv, sys
import numpy as np

M = {"femur1": (4, "C8"), "femur2": (5, "C5"), "femur3": (6, "C9"), "femur4": (7, "C6"),
     "tibia2": (9, "ENC_T2"), "tibia4": (11, "C10")}
r = list(csv.DictReader(open(sys.argv[1] + "/caminata.csv")))
for n, (i, c) in M.items():
    s = [x for x in r if x["articulacion"] == n and x.get(c)]
    if len(s) < 30:
        print(f"{n}: sin datos"); continue
    o = np.array([float(x[f"orden_{i}"]) for x in s])
    v = np.array([float(x[c]) for x in s])
    v = np.array([np.median(v[max(0, k - 3):k + 4]) for k in range(len(v))])
    cc = max(abs(np.corrcoef(v[k:], o[:len(o) - k])[0, 1]) if v[k:].std() > 0 else 0 for k in range(9))
    ok = cc > 0.85 and np.ptp(v) > 8
    print(f"{n}: {'RESPONDE' if ok else 'NO responde'}  (parecido {cc:.2f}, sensor {c} recorre {np.ptp(v):.0f} cuentas)")
