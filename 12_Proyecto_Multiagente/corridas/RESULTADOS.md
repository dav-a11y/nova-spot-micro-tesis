# Corridas del MAPPO

## 31-dic-2026: entrenamiento en terreno irregular, semilla 1 (red B, parte de `estable_B_s3`, 130 min, +29 M de pasos)

En cada episodio se genera un relieve nuevo, con un desnivel al azar entre 0 y 6 cm; σ inicial 0,2. La evaluación usa
10 episodios de 15 s por marcha, con empujones, en relieves nunca vistos (semillas 9000+), con un desnivel fijo por
prueba.

**Caídas (gateo / trote / galope):**

| Desnivel | Marcha nominal | B entrenada en plano | **B entrenada en terreno** |
|---|---|---|---|
| plano | 0 / 0 / 100 % | 0 / 0 / 0 % | **0 / 0 / 0 %** |
| 2 cm | 10 / 10 / 100 % | 0 / 0 / 10 % | **0 / 0 / 0 %** |
| 4 cm | 0 / 30 / 100 % | 10 / 0 / 50 % | **0 / 0 / 0 %** |
| 6 cm | 0 / 20 / 100 % | 50 / 0 / 80 % | **10 / 0 / 0 %** |

**Error de velocidad de la red entrenada en terreno (m/s; gateo / trote / galope):**

| Desnivel | Error de velocidad |
|---|---|
| plano | 0,019 / 0,020 / 0,034 |
| 2 cm | 0,018 / 0,023 / 0,037 |
| 4 cm | 0,021 / 0,028 / 0,045 |
| 6 cm | 0,027 / 0,034 / 0,057 |

Todos quedan por debajo del 20 % de la velocidad pedida.

- **Cumple la meta de la fase 2:** ≥ 90 % sin caídas en terreno nunca visto, con empujones, y error de velocidad
  < 20 %.
- En plano no empeora; el error de velocidad incluso baja un poco.
- El giro empeora algo, de 0,07–0,2 a 0,10–0,23 rad/s.
- Al final del entrenamiento: 0 % de caídas y episodios completos (1 000 pasos).
- Faltan las semillas 2 y 3 para dar media ± desviación.

## 31-dic-2026: comparación de redes del actor, completa (3 semillas por red)

Política final, media ± desviación de las semillas 1–3. Todas entrenan 130 min con 12 × 5 entornos en modo residuo.
C hace ~26 M de pasos; las demás, ~35 M. Prueba: 5 episodios de 15 s por marcha con empujones.

| Red | Gateo: error vel. / giro | Trote: error vel. / giro | Galope: caídas / error vel. / giro |
|---|---|---|---|
| A (256 relu – 128 tanh) | 0,031 ± 0,003 / 0,128 ± 0,034 | 0,032 ± 0,016 / 0,121 ± 0,025 | 0 % / 0,094 ± 0,043 / 0,286 ± 0,114 |
| **B** (256 relu – 128 relu – 64 tanh) | **0,022 ± 0,004 / 0,081 ± 0,011** | **0,028 ± 0,003** / 0,116 ± 0,004 | **0 % / 0,036 ± 0,002** / 0,213 ± 0,049 |
| C (512 relu – 256 relu – 128 tanh) | 0,036 ± 0,013 / 0,127 ± 0,042 | 0,033 ± 0,006 / **0,107 ± 0,015** | 0 % / 0,076 ± 0,036 / 0,332 ± 0,101 |
| D (256 elu – 128 elu – 64 elu) | 0,038 ± 0,018 / 0,125 ± 0,021 | 0,050 ± 0,039 / 0,178 ± 0,059 | 7 ± 12 % / 0,103 ± 0,084 / 0,219 ± 0,037 |

En gateo y trote no hubo caídas con ninguna red.

**Decisión: red B.**
- **Error de velocidad:** el menor en las 3 marchas. En galope es 2–3 veces menor que el de las otras redes.
- **Giro:** el menor en gateo y galope. En trote, C es apenas mejor (0,107 frente a 0,116).
- **Semillas:** es la red más regular. Su desviación de la velocidad en galope es 0,002, frente a 0,036–0,084 en las demás.
- **A y C** a veces aprenden bien el galope: con la semilla 3 tuvieron errores de 0,046 y 0,042. Pero no siempre.
- **D** (elu) es la más irregular: en galope tuvo un 20 % de caídas con la semilla 3 y un error de 0,199 con la 1.
- Ninguna de las otras 3 justifica cambiar la red propuesta.

## 29-dic-2026: entrenamiento estabilizado, red B, 3 semillas (residuo, 130 min, 12 × 5 entornos, ~35 M de pasos)

Corridas en `corridas/estable_B_s1..3`. La evaluación usa la misma prueba que antes: 5 episodios de 15 s por marcha, con
comando fijo y empujones. Los valores son media ± desviación de las 3 semillas.

| Política | Gateo: caídas / error vel. / error giro | Trote: caídas / error vel. / error giro | Galope: caídas / error vel. / error giro |
|---|---|---|---|
| Semilla 1 del 27-dic, sin estabilizar (15,6 M) | 0 % / 0,038 / 0,122 | 0 % / 0,058 / 0,166 | 20 % / 0,105 / 0,258 |
| **Estabilizado, política final** | **0 % / 0,022 ± 0,004 / 0,081 ± 0,011** | **0 % / 0,028 ± 0,003 / 0,116 ± 0,004** | **0 % / 0,036 ± 0,002 / 0,213 ± 0,049** |
| Estabilizado, `politica_mejor` | 0 % / 0,025 ± 0,006 / 0,085 ± 0,003 | 7 ± 12 % / 0,032 ± 0,009 / 0,107 ± 0,028 | 0 % / 0,034 ± 0,007 / 0,221 ± 0,061 |

**Por semilla:**

| Semilla | Gateo: error vel. / giro | Trote: error vel. / giro | Galope: error vel. / giro |
|---|---|---|---|
| 1 | 0,025 / 0,092 | 0,030 / 0,112 | 0,033 / 0,173 |
| 2 | 0,024 / 0,080 | 0,029 / 0,120 | 0,037 / 0,268 |
| 3 | 0,018 / 0,071 | 0,025 / 0,116 | 0,037 / 0,197 |

- **Ninguna caída en las 3 marchas con las 3 semillas.** El error de velocidad baja a la mitad o menos frente al
  27-dic, y el galope ya no se cae.
- Las semillas dan resultados muy parecidos. El giro del galope es lo que más varía, entre 0,17 y 0,27.
- **Se reporta la política final.** `politica_mejor` no es mejor: en la semilla 1 cae en el 20 % de los episodios
  de trote. Mide el retorno de entrenamiento, que no coincide exactamente con esta prueba.

## 30-dic-2026: comparación de redes del actor (B con 3 semillas; A, C y D con 2)

Política final, media ± desviación entre semillas. Todas entrenan 130 min con 12 × 5 entornos en modo residuo. C es
más grande y en ese tiempo solo alcanza ~26 M de pasos; las demás hacen ~35 M.

| Red | Gateo: error vel. / giro | Trote: error vel. / giro | Galope: error vel. / giro | Recompensa/paso galope |
|---|---|---|---|---|
| A (256 relu – 128 tanh) | 0,031 ± 0,004 / 0,144 | 0,038 ± 0,017 / 0,135 | 0,117 ± 0,018 / 0,352 | 1,24 |
| **B** (256 relu – 128 relu – 64 tanh) | **0,022 ± 0,004 / 0,081** | **0,028 ± 0,003 / 0,116** | **0,036 ± 0,002 / 0,213** | **1,80** |
| C (512 relu – 256 relu – 128 tanh) | 0,042 ± 0,012 / 0,143 | 0,037 ± 0,001 / 0,116 | 0,093 ± 0,029 / 0,366 | 1,41 |
| D (256 elu – 128 elu – 64 elu) | 0,045 ± 0,018 / 0,114 | 0,062 ± 0,046 / 0,196 | 0,122 ± 0,108 / 0,218 | 1,45 |

- **Ninguna red se cae** (0 % en todas las marchas y semillas). La diferencia está en qué tan bien siguen el comando.
- **B es la mejor en las 3 marchas** y la más estable entre semillas. En galope su error de velocidad es 3 veces
  menor que el de A, C y D.
- A, la red de 2 capas, no alcanza el galope.
- C, la más grande, aprende más lento por paso de reloj.
- D, con elu, varía mucho entre semillas: en galope el error fue de 0,046 con una semilla y 0,199 con la otra.
- **Decisión provisional: red B.** Faltan las semillas 3 de A, C y D para cerrar la tabla con 3 semillas por red.

## 29-dic-2026: comparación de redes del actor, red A, semilla 1

| Red | Capas del actor |
|---|---|
| A | 256 relu – 128 tanh |
| **B** (propuesta) | 256 relu – 128 relu – 64 tanh |
| C | 512 relu – 256 relu – 128 tanh |
| D | 256 elu – 128 elu – 64 elu |

Todas se entrenan igual que B: 130 min, 12 × 5 entornos, residuo.

| Red, semilla 1, política final | Gateo: caídas / error vel. / error giro | Trote: caídas / error vel. / error giro | Galope: caídas / error vel. / error giro |
|---|---|---|---|
| B | 0 % / 0,025 / 0,092 | 0 % / 0,030 / 0,112 | 0 % / 0,033 / 0,173 |
| A | 0 % / 0,028 / 0,163 | 0 % / 0,050 / 0,144 | 0 % / **0,105** / **0,350** |

- **A** (2 capas) tampoco se cae, pero sigue peor el comando. En el galope el error de velocidad es 3 veces el de
  B y el de giro el doble. Su recompensa por paso al final del entrenamiento es 1,82, frente a 2,13 de B.
- Faltan las semillas 2 y 3 de A y las 3 semillas de C y D. Se lanzaron el 30-dic a las 05:03 con
  `cola_redes.sh 130 12 5 "A C D" 1 2 3`.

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
