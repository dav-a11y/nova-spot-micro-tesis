"""Sensores del robot para el panel: lectura, estado de cada sensor y estimación de los que faltan.

Cada paso de control llega una orden S (12 grados de servo) y una respuesta R del Uno con los sensores (o, en
modo simulado, unos sensores sintéticos con las mismas fallas conocidas). Procesador.cuadro() convierte ese par
en lo que muestra la página: ángulos ordenados y medidos, patas en el aire, la tabla de sensores y las líneas
S/R tal como viajan por el cable.
"""
from __future__ import annotations

import random
from collections import deque

import numpy as np

from comun import PATAS, R, UMBRAL_AIRE_DEG

# ══ SECCIÓN panel-mapa-sensores · Qué sensor mide cada articulación ══
# Fémures y tibias: campo, k y respaldo en sensores_robot.json (el mismo archivo que usa la política).
# Coxas: potenciómetros del multiplexor sin calibración en grados; coxa 1 = C0, coxa 2 = C1, coxa 4 = C2
# (firmware: muxCoxa4 = 2) y, por descarte, coxa 3 = C3. Se aproxima con CUENTAS_POR_GRADO = 2,45.
CAMPO_COXA = {1: "C0", 2: "C1", 3: "C3", 4: "C2"}
NUM = [R.NUM_PATA[n] for _, n in PATAS]            # patas del panel (FL, FR, RL, RR) -> número de pata 1-4
NOMBRE_PATA = {1: "del. der.", 2: "del. izq.", 3: "tras. der.", 4: "tras. izq."}
VENTANA_S = 3.0          # ventana para decidir si un sensor sigue la orden y para la ganancia media
R_MIN = 0.5              # correlación mínima con la orden retrasada para dar el sensor por bueno
ORDEN_MIN_DEG = 3.0      # por debajo de esta variación de la orden no se puede juzgar el seguimiento

# Referencias de los sensores en BASE para el modo simulado (valores típicos del robot).
REF_SIM = {**{c: 512 for c in R.SENSORES if c.startswith("C")},
           **{c: 2048 for c in R.SENSORES if c.startswith("ENC")},
           **{c: -1 for c in R.SENSORES if c.startswith("IMU")}}


def a_crudo(campo, ref, d_servo, k):
    """Lectura que daría el sensor con la articulación movida d_servo grados de servo desde BASE."""
    d = k * d_servo
    if campo.startswith("ENC"):
        return int(round(ref + d * 4096.0 / 360.0)) % 4096
    return int(round(ref + d))


def sensores_simulados(actual, cal, ruido=1.0):
    """Lecturas sintéticas a partir de la posición simulada de cada servo (grados).

    Reproduce las fallas conocidas de sensores_robot.json para que la página se vea como con el robot:
    un encoder marcado «sin_sensor» no responde (-1) y un potenciómetro «sin_sensor» queda fijo.
    """
    v = dict(REF_SIM)
    malos = []
    for p in (1, 2, 3, 4):
        v[CAMPO_COXA[p]] = int(REF_SIM[CAMPO_COXA[p]] + R.CUENTAS_POR_GRADO * (actual[p - 1] - R.BASE[p - 1])
                               + random.gauss(0, ruido))
        for tipo, i in (("femur", 3 + p), ("tibia", 7 + p)):
            c = cal.get(f"{R.PATA[p]}_{tipo}_joint")
            if not c:
                continue
            for s in (c, c.get("respaldo")):
                if not s:
                    continue
                if s is c and c.get("sin_sensor"):
                    malos.append(s["campo"])
                    continue
                v[s["campo"]] = a_crudo(s["campo"], REF_SIM[s["campo"]], actual[i] - R.BASE[i], s["k"]) \
                    + int(random.gauss(0, ruido))
    # Un campo que otra articulación usa de respaldo sí da lectura (como ENC_T1, que en el robot lee el
    # encoder del fémur 2); si no, el encoder dañado responde -1 y el potenciómetro dañado queda fijo.
    usados = {s["campo"] for c in cal.values() if isinstance(c, dict)
              for s in (c, c.get("respaldo")) if s and "campo" in s and not (s is c and c.get("sin_sensor"))}
    for campo in malos:
        if campo not in usados:
            v[campo] = -1 if campo.startswith("ENC") else REF_SIM[campo]
    return v


class Procesador:
    """Convierte cada par orden/respuesta en un cuadro para la página.

    Ángulos en grados de servo respecto a la postura de pie (BASE más la calibración de postura) con el signo
    del modelo: fémur + = adelante, tibia + = levantar, coxa + = abrir.
    """

    def __init__(self, ref, dt, cal, tibia1_fija=False):
        """ref: lecturas de los sensores con los servos en BASE; dt: periodo de control; cal: sensores_robot.json;
        tibia1_fija: en el robot la tibia 1 va fija (30-nov-2026) y en la pantalla se mueve con el fémur 1."""
        self.ref, self.dt, self.cal = ref, dt, cal
        self.tibia1_fija = tibia1_fija
        self.femur1_nom_prev = None
        self.rampa = round(1.0 / dt)
        n = max(10, round(VENTANA_S / dt))
        self.hist_orden = deque(maxlen=n + R.RETARDO_PASOS)     # (8,) ordenado de fémures y tibias
        self.hist_med = deque(maxlen=n)                        # (8,) medido (nan si no hay lectura)
        self.hist_coxa = deque(maxlen=n + R.RETARDO_PASOS)
        self.cal_f = [R.CAL_POSTURA.get(str(p), 0.0) for p in NUM]
        self.cal_t = [R.CAL_TIBIA.get(str(p), 0.0) for p in NUM]

    # ══ SECCIÓN panel-angulos · Orden y medida en grados de cada articulación ══
    # Orden: grados de servo respecto a BASE, con el signo de cada servo y menos la calibración de postura.
    # Medida: delta_modelo de ejecutar_politica_robot.py, la misma conversión que ve la política PPO.
    def _ordenados(self, g):
        rel = lambda i, s, c: s * (g[i] - R.BASE[i]) - c          # noqa: E731
        femur = [rel(3 + p, R.SIGNO_FEMUR[p], c) for p, c in zip(NUM, self.cal_f)]
        tibia = [rel(7 + p, R.SIGNO_TIBIA[p], c) for p, c in zip(NUM, self.cal_t)]
        coxa = [rel(p - 1, R.SIGNO_COXA[p], 0.0) for p in NUM]
        return femur, tibia, coxa

    def _medido(self, nombre, valores, c_postura):
        """(ángulo, campo usado) o (None, motivo)."""
        c = self.cal.get(nombre)
        if not c:
            return None, "sin calibración"
        try:
            dq = R.delta_modelo(nombre, valores, self.ref, self.cal)
        except (KeyError, ZeroDivisionError):
            return None, "sin lectura"
        if dq is None:
            return None, "sin lectura"
        principal = c["campo"]
        ok = valores.get(principal, -1) >= 0 and R.lectura_valida(principal, valores[principal]) \
            and self.ref.get(principal, -1) >= 0
        usado = principal if ok or "respaldo" not in c else c["respaldo"]["campo"]
        return -dq - c_postura, usado

    # ══ SECCIÓN panel-estimacion · Estimación de los sensores que faltan ══
    # Un sensor se da por malo si no responde, si sensores_robot.json lo marca «sin_sensor» o si en los
    # últimos 3 s no sigue a su orden retrasada 87 ms (correlación < 0,5). Su valor se estima «como si
    # funcionara»: la orden retrasada 87 ms, alrededor de su media, por la ganancia media (amplitud medida /
    # amplitud ordenada) de las articulaciones del mismo tipo cuyos sensores sí funcionan.
    def _seguimiento(self, j, ordenes, medidas):
        """Correlación y ganancia del sensor j con su orden retrasada (None si no se puede juzgar)."""
        if len(medidas) < medidas.maxlen // 2:
            return None, None
        # Orden de hace RETARDO_PASOS pasos frente a cada medida (al principio se repite la primera orden).
        ords = list(ordenes)
        falta = len(medidas) + R.RETARDO_PASOS - len(ords)
        ords = [ords[0]] * max(0, falta) + ords
        o = np.array([x[j] for x in ords[len(ords) - len(medidas) - R.RETARDO_PASOS:len(ords) - R.RETARDO_PASOS]],
                     float)
        m = np.array([x[j] for x in medidas], float)
        ok = ~np.isnan(m)
        if ok.sum() < 10 or np.std(o[ok]) < ORDEN_MIN_DEG / 2:
            return None, None
        if np.std(m[ok]) < 1e-6:
            return 0.0, 0.0
        r = float(np.corrcoef(o[ok], m[ok])[0, 1])
        return r, float(np.std(m[ok]) / np.std(o[ok]))

    def cuadro(self, t, paso, fase, orden, nominal, valores):
        """Un paso de control: orden S enviada (12 grados de servo), marcha nominal sin PPO y respuesta R."""
        femur, tibia, coxa = self._ordenados(orden)
        tibia_nom = self._ordenados(nominal)[1]
        ordenado = femur + tibia
        nombres = [f"{R.PATA[p]}_{tipo}_joint" for tipo in ("femur", "tibia") for p in NUM]
        c_post = self.cal_f + self.cal_t
        medidos, usados = zip(*[self._medido(n, valores, c) for n, c in zip(nombres, c_post)])
        if paso == self.rampa:
            # Al terminar la rampa (los servos venían de BASE) se empieza de nuevo la ventana de seguimiento.
            self.hist_orden.clear(); self.hist_med.clear(); self.hist_coxa.clear()
        self.hist_orden.append(ordenado)
        self.hist_med.append([np.nan if v is None else v for v in medidos])

        # Estado de cada sensor y ganancia media por tipo (fémur, tibia) de los que funcionan.
        estado, ganancia = [], {0: [], 1: []}
        for j, n in enumerate(nombres):
            r, g = self._seguimiento(j, self.hist_orden, self.hist_med)
            if self.cal.get(n, {}).get("sin_sensor"):
                e = "no sigue (sensores_robot.json)"
            elif medidos[j] is None:
                e = "sin lectura"
            elif r is not None and r < R_MIN:
                e = f"no sigue la orden (r = {r:.2f})"
            else:
                e = "ok"
                if g is not None and r is not None:
                    ganancia[j // 4].append(g)
            estado.append((e, r))
        g_media = {k: float(np.clip(np.mean(v), 0.3, 2.0)) if v else 1.0 for k, v in ganancia.items()}

        retrasada = self.hist_orden[max(0, len(self.hist_orden) - 1 - R.RETARDO_PASOS)]
        media_orden = np.mean(np.array(self.hist_orden, float), 0)
        final, estimado = [], []
        for j in range(8):
            if estado[j][0] == "ok":
                final.append(round(medidos[j], 2)); estimado.append(False)
            else:
                v = media_orden[j] + g_media[j // 4] * (retrasada[j] - media_orden[j])
                final.append(round(float(v), 2)); estimado.append(True)

        filas = self._filas(nombres, valores, ordenado, final, estimado, estado, usados, coxa, orden)
        # Pata en el aire según la orden nominal (sin corrección PPO); +1,5° por el redondeo a grados enteros.
        aire = [x > UMBRAL_AIRE_DEG + 1.5 for x in tibia_nom]
        # Tibia 1 fija: en la pantalla se mueve con el fémur 1.
        # 30-nov-2026 (pedido del operador): en el robot la tibia 1 queda fija en 40° y en la pantalla no se
        # veía moverse. Solo en lo que se muestra (no en el robot ni en el registro), la tibia 1 toma la señal
        # del fémur 1 (ordenada y medida), marcada como estimada (violeta), y la pata 1 se ilumina «en el aire»
        # mientras el fémur 1 nominal avanza (fase de vuelo: el pie va hacia adelante).
        # Las listas van en el orden del panel (FL, FR, RL, RR = patas 2, 1, 4, 3): la pata 1 está en NUM.index(1).
        tibia = list(tibia)
        if self.tibia1_fija:
            k = NUM.index(1)
            tibia[k] = femur[k]
            final[4 + k], estimado[4 + k] = final[k], True
            f1 = self._ordenados(nominal)[0][k]
            if self.femur1_nom_prev is not None:
                aire[k] = f1 - self.femur1_nom_prev > 0.05
            self.femur1_nom_prev = f1
        r_campos = [valores.get(c, -1) for c in R.SENSORES]
        return {"t": round(float(t), 3), "fase": round(float(fase), 4), "rampa": paso < self.rampa,
                "aire": aire, "femur": [round(x, 1) for x in femur], "tibia": [round(x, 1) for x in tibia],
                "coxa": [round(x, 1) for x in coxa],
                "femur_med": final[:4], "tibia_med": final[4:],
                "femur_est": estimado[:4], "tibia_est": estimado[4:],
                "ganancia": {"femur": round(g_media[0], 2), "tibia": round(g_media[1], 2)},
                "sensores": filas,
                "s_linea": "S," + ",".join(map(str, orden)),
                "r_linea": f"R,{int(round(t * 1000))}," + ",".join(map(str, r_campos))}

    # ══ SECCIÓN panel-tabla-sensores · Tabla de sensores ══
    # Una fila por articulación: lectura cruda (cuentas del ADC o 0-4095 del encoder), ángulo medido u
    # estimado, ángulo ordenado y estado. Si el sensor falta, la lectura cruda también se estima (≈) con la
    # calibración inversa, para ver qué marcaría si funcionara.
    def _filas(self, nombres, valores, ordenado, final, estimado, estado, usados, coxa, orden):
        filas = []
        for j, n in enumerate(nombres):
            p = NUM[j % 4]
            tipo = "Fémur" if j < 4 else "Tibia"
            c = self.cal.get(n, {})
            campo = usados[j] if usados[j] in R.SENSORES else c.get("campo", "—")
            s = c if campo == c.get("campo") else c.get("respaldo", c)
            crudo, crudo_est = valores.get(campo, -1), False
            if estimado[j] and s.get("k"):
                signo = R.SIGNO_FEMUR[p] if j < 4 else R.SIGNO_TIBIA[p]
                cpost = self.cal_f[j % 4] if j < 4 else self.cal_t[j % 4]
                d_servo = signo * (final[j] + cpost)            # grados de servo desde BASE
                ref = self.ref.get(campo, -1)
                ref = ref if ref >= 0 else REF_SIM.get(campo, 0)   # sin referencia: valor típico del sensor
                crudo, crudo_est = a_crudo(campo, ref, d_servo, s["k"]), True
            filas.append({"articulacion": f"{tipo} {p} ({NOMBRE_PATA[p]})", "campo": campo,
                          "tipo": "encoder" if campo.startswith("ENC") else "potenciómetro",
                          "crudo": crudo, "crudo_est": crudo_est, "medido": final[j], "estimado": estimado[j],
                          "ordenado": round(ordenado[j], 1), "estado": estado[j][0],
                          "r": None if estado[j][1] is None else round(estado[j][1], 2)})
        # Coxas: potenciómetro sin calibrar en grados (se aproxima con 2,45 cuentas por grado).
        self.hist_coxa.append(coxa)
        for k, p in enumerate(NUM):
            campo = CAMPO_COXA[p]
            v, ref = valores.get(campo, -1), self.ref.get(campo, -1)
            fila = {"articulacion": f"Coxa {p} ({NOMBRE_PATA[p]})", "campo": campo, "tipo": "potenciómetro",
                    "ordenado": round(coxa[k], 1), "r": None}
            retr = self.hist_coxa[max(0, len(self.hist_coxa) - 1 - R.RETARDO_PASOS)][k]
            if v >= 0 and ref >= 0 and R.lectura_valida(campo, v):
                quieta = np.ptp([x[k] for x in self.hist_coxa]) < 1.0
                fila.update(crudo=v, crudo_est=False, medido=round((v - ref) / R.CUENTAS_POR_GRADO, 1),
                            estimado=False, estado="ok (orden fija)" if quieta else "ok")
            else:
                d_servo = orden[p - 1] - R.BASE[p - 1]
                fila.update(crudo=int(round((ref if ref >= 0 else 512) + R.CUENTAS_POR_GRADO * d_servo)),
                            crudo_est=True, medido=round(retr, 1), estimado=True, estado="sin lectura")
            filas.append(fila)
        # IMU BNO055: no se puede estimar a partir de las órdenes; se muestra solo si responde.
        h, ro, pi = (valores.get(c, -1) for c in ("IMU_H", "IMU_R", "IMU_P"))
        imu = h != -1 or ro != -1 or pi != -1
        filas.append({"articulacion": "Cuerpo (IMU BNO055)", "campo": "IMU", "tipo": "IMU",
                      "crudo": f"{h},{ro},{pi}" if imu else -1, "crudo_est": False,
                      "medido": f"guiñada {h / 16:.1f}°, roll {ro / 16:.1f}°, pitch {pi / 16:.1f}°" if imu else None,
                      "estimado": False, "ordenado": None,
                      "estado": "ok" if imu else "sin lectura (no se puede estimar)", "r": None})
        return filas
    # ══ FIN DE SECCIÓN ══
