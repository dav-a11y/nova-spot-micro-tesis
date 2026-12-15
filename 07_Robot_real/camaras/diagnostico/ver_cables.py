#!/usr/bin/env python3
"""Ventana en vivo: qué sensor sigue a su articulación mientras camina, para encontrar el cable malo
(30-nov-2026). Uso: ver_cables.py <carpeta de la grabación>"""
import csv, io, sys, time, tkinter as tk
from pathlib import Path
import numpy as np

csv_p = Path(sys.argv[1]) / "caminata.csv"
S = [("Pata 1 fémur", 4, "C8"), ("Pata 2 fémur", 5, "C5"), ("Pata 3 fémur", 6, "C9"),
     ("Pata 4 fémur", 7, "C6"), ("Pata 4 tibia", 11, "C10")]
v = tk.Tk(); v.title("Cables: verde = sigue la orden"); v.attributes("-topmost", True); v.configure(bg="black")
tk.Label(v, text="Mueva UN cable a la vez y diga cuál", font=("DejaVu Sans", 20), fg="white", bg="black").pack(padx=20, pady=10)
L = []
for n, _, _ in S:
    e = tk.Label(v, text=n, font=("DejaVu Sans", 32, "bold"), width=24, bg="gray"); e.pack(padx=20, pady=4); L.append(e)
pie = tk.Label(v, text="esperando datos", font=("DejaVu Sans", 18), fg="white", bg="black"); pie.pack(pady=8)


def actualizar():
    try:
        t = csv_p.read_text()
        t = t[:t.rfind("\n") + 1]
        r = list(csv.DictReader(io.StringIO(t)))[-130:]
        if len(r) > 60:
            for e, (n, i, c) in zip(L, S):
                o = np.array([float(x["orden_%d" % i]) for x in r])
                m = np.array([float(x[c]) for x in r])
                m = np.array([np.median(m[max(0, k - 2):k + 3]) for k in range(len(m))])
                cc = max(abs(np.corrcoef(m[k:], o[:len(o) - k])[0, 1]) if m[k:].std() > 0 else 0 for k in range(0, 8))
                e.config(text=f"{n}: {'BIEN' if cc > 0.8 else 'regular' if cc > 0.5 else 'NO SIGUE'}",
                         bg="#2e9e4f" if cc > 0.8 else "#d9a400" if cc > 0.5 else "#c0392b", fg="white")
            pie.config(text=f"t = {float(r[-1]['t']):.0f} s   (se actualiza solo)")
    except (OSError, ValueError, KeyError, TypeError):
        pass
    v.after(500, actualizar)


actualizar(); v.mainloop()
