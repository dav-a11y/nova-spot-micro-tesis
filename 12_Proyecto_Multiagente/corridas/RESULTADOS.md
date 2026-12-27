# Corridas del MAPPO

## 27-dic-2026: entrenamiento largo, semilla 1 (red B, residuo, 130 min, 15,6 M de pasos)

Solo 15,6 M de pasos en vez de ~32 M: desde el minuto 20 el PC estuvo ocupado con otros programas y la velocidad
bajó de ~3 700 a ~1 800 pasos/s.

**Evaluación** (5 episodios de 15 s por marcha, comando fijo, con empujones):

| Política | Gateo: caídas / error vel. / error giro | Trote: caídas / error vel. / error giro | Galope: caídas / error vel. / error giro |
|---|---|---|---|
| MAPPO 10 min acelerado (2,48 M) | 0 % / 0,065 / 0,127 | 0 % / 0,120 / 0,232 | **0 %** / **0,061** / 0,279 |
| **Semilla 1, 130 min (15,6 M)** | **0 % / 0,038 / 0,122** | **0 % / 0,058 / 0,166** | 20 % / 0,105 / 0,258 |

- Gateo y trote mejoran mucho (error de velocidad a la mitad).
- **El galope empeora** (20 % de caídas) y en el entrenamiento las caídas suben al final:

| Minuto | Pasos (M) | Recompensa/paso | Caídas | KL | Fracción recortada | σ de la acción |
|---|---|---|---|---|---|---|
| 10 | 4,1 | 1,77 | 9 % | 0,009 | 0,12 | 0,23 |
| 80 | 11,2 | 1,94 | **6 %** | 0,018 | 0,22 | 0,09 |
| 120 | 15,6 | 1,91 | 19 % | 0,024 | 0,26 | 0,07 |

**Diagnóstico:** la recompensa se estanca desde el minuto 20, la σ de la acción baja sin freno (0,40 → 0,07, sin
bono de entropía) y la KL y la fracción recortada suben (0,26 es alta): las actualizaciones se vuelven demasiado
grandes para una política casi determinista y la política se desestabiliza. El mejor punto (minuto 80) se perdió
porque solo se guarda la última política.

## 26-dic-2026: versión acelerada, 10 min (11 procesos × 4 entornos, red B, residuo, semilla 1)

Mismo algoritmo y mismos 10 minutos que la corrida del 23-dic, pero a ~4 200 pasos/s en vez de ~930:
**2,48 M de pasos** (antes 0,56 M). Al final del entrenamiento: 0 % de caídas, episodios completos (1000 pasos).

**Evaluación** (igual que el 23-dic: 5 episodios de 15 s por marcha, comando fijo, con empujones):

| Política | Gateo: caídas / error vel. / error giro | Trote: caídas / error vel. / error giro | Galope: caídas / error vel. / error giro |
|---|---|---|---|
| Marcha nominal (sin aprender) | 0 % / 0,134 / 0,272 | 0 % / 0,192 / 0,348 | 100 % / 0,330 / — |
| MAPPO residuo, 10 min, 23-dic (0,56 M) | 0 % / 0,072 / **0,091** | 0 % / 0,239 / **0,164** | 100 % / 0,302 / — |
| **MAPPO residuo, 10 min acelerado (2,48 M)** | **0 % / 0,065** / 0,127 | **0 % / 0,120** / 0,232 | **0 % / 0,061 / 0,279** |

- **El galope ya no se cae** y sigue la velocidad (antes caía en el 100 % de los episodios).
- El error de velocidad del trote baja a la mitad; el giro del gateo y del trote empeora un poco frente al 23-dic.
- Para reproducir: `codigo/mappo/entrenar.py --modo residuo --minutos 10` y
  `codigo/mappo/evaluar.py --politica corridas/acelerado_10min/politica.pt --episodios 5`.

## 23-dic-2026: elección del modo de acción (10 min cada uno, 6 entornos, red B, semilla 1)

**Entrenamiento** (últimas iteraciones, unos 556 000 pasos):

| Modo | Caídas en entrenamiento | Duración de episodios (máx. 1000) | KL del actor |
|---|---|---|---|
| **residuo** (corrige la marcha nominal) | **8 %** | **965** | 1,4e-2 |
| absoluto (desde cero) | 58 % | 648 | 9,8e-3 |

**Evaluación:** 5 episodios de 15 s por marcha, comando fijo, con empujones, semillas 9000+.

| Política | Gateo: caídas / error vel. / error giro | Trote: caídas / error vel. / error giro | Galope: caídas / error vel. |
|---|---|---|---|
| Marcha nominal (sin aprender) | 0 % / 0,134 / 0,272 | 0 % / 0,192 / 0,348 | **100 %** / 0,330 |
| MAPPO residuo, 10 min | **0 % / 0,072 / 0,091** | 0 % / 0,239 / **0,164** | **100 %** / 0,302 |
| MAPPO absoluto, 10 min | 100 % | 100 % | 100 % |

**Decisión: modo "residuo".**
- En 10 minutos ya mejora el gateo: la mitad del error de velocidad y un tercio del de giro.
- También mejora el giro del trote.
- El modo absoluto todavía se cae en todo.

**Pendiente, con más entrenamiento:**
- **el galope** (sigue cayendo, igual que la marcha nominal);
- **la velocidad del trote** (camina sin caer, pero avanza poco).

Son solo 10 minutos (unos 0,5 M de pasos); el entrenamiento largo empieza en el siguiente paso.

Para reproducir: `codigo/mappo/entrenar.py --modo residuo|absoluto --minutos 10 --entornos 6` y
`codigo/mappo/evaluar.py --politica corridas/modo_*/politica.pt --episodios 5`.
