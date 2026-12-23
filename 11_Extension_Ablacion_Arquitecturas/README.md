# 11 · Extensión del proyecto: ablación de arquitecturas de red

> **Apartado nuevo (17-dic-2026), posterior a la tesis.** No modifica nada del trabajo de grado: las carpetas 01–10,
> las políticas entregadas y sus resultados siguen exactamente igual. Aquí solo se añade un estudio nuevo que parte de
> esas políticas.

**Pregunta:** el robot aprende a caminar con PPO, y la red neuronal de la tesis es la que trae Stable-Baselines3
(2 capas de 64 neuronas tanh). ¿Esa red es la mejor? ¿Qué pasa con redes más anchas, más profundas o con ReLU? ¿Y
**por qué** unas funcionan y otras no?

**Respuesta corta:**

1. Ninguna red gana en las tres marchas.
2. Las redes **más anchas que la de la tesis y que terminan en tanh** mejoran mucho las marchas difíciles:
   - galope: de 33 % a 80 % de viabilidad;
   - trote: de 52 % a ~85 %.
3. La más fiable en conjunto es **a4 (128 ReLU → 64 tanh)**.
4. Una red **todo ReLU no aprende**. Su crítico genera gradientes enormes que, tras el recorte de PPO, dejan al actor
   sin poder moverse.

---

## Contenido

1. [Qué es una ablación y qué se comparó](#1-qué-es-una-ablación-y-qué-se-comparó)
2. [Cómo se hizo (para que sea justo)](#2-cómo-se-hizo-para-que-sea-justo)
3. [Resultados: cuadro comparativo](#3-resultados-cuadro-comparativo)
4. [Resultados por marcha](#4-resultados-por-marcha)
5. [Por qué: tanh, ReLU y el crítico](#5-por-qué-tanh-relu-y-el-crítico)
6. [Por qué cada red quedó donde quedó](#6-por-qué-cada-red-quedó-donde-quedó)
7. [Conclusiones y regla para redes futuras](#7-conclusiones-y-regla-para-redes-futuras)
8. [Límites](#8-límites)
9. [Simulaciones en MuJoCo: cada red caminando](#9-simulaciones-en-mujoco-cada-red-caminando)
10. [Archivos, presentación y cómo reproducir](#10-archivos-presentación-y-cómo-reproducir)

---

## 1. Qué es una ablación y qué se comparó

Una **ablación** cambia **una sola pieza** de un sistema y deja todo lo demás igual, para medir cuánto aporta esa
pieza. Aquí la pieza es la **arquitectura de la red**: el número de capas, el número de neuronas y la función de
activación. Todo lo demás es idéntico a la tesis:

- la recompensa y sus pesos;
- el modelo de servos medido en el robot;
- la marcha nominal;
- los hiperparámetros de PPO;
- el número de pasos de entrenamiento.

PPO usa **dos redes**:

- **Actor:** mira 22 datos (ángulos de 8 articulaciones, la fase de la marcha y la corrección anterior) y decide las
  **12 correcciones** de los servos.
- **Crítico:** con los mismos 22 datos estima **qué tan buena** es la situación (un número). Sirve para que el actor
  sepa si una acción fue mejor o peor de lo esperado.

En cada arquitectura, actor y crítico usan las mismas capas, cada uno con su propia red.

![Las 5 redes](graficas/01_redes.png)

| Red | Capas ocultas | Idea que se prueba |
|---|---|---|
| **base** | 64 tanh → 64 tanh | La red de la tesis (referencia) |
| **a1** | 128 tanh → 64 tanh → 32 tanh | ¿Ayuda una red piramidal más grande, toda tanh? |
| **a3** | 64 ReLU → 64 ReLU | ¿Qué pasa si solo se cambia tanh por ReLU? |
| **a4** | 128 ReLU → 64 tanh | Entrada ancha con ReLU y cierre tanh |
| **a5** | 128 ReLU → 64 ReLU → 32 tanh | Piramidal con ReLU y cierre tanh |

Se probaron las **3 marchas** que en la tesis no llegaban al 100 % de viabilidad: **trote** (51,7 %), **galope**
(33,3 %) y **carrera** (95 %).

### tanh y ReLU en un dibujo

![tanh frente a ReLU](graficas/02_tanh_relu.png)

- **tanh** entrega valores entre −1 y 1: tiene **techo**. Cuando la entrada es grande, la neurona se **satura** (se
  queda pegada en ±1) y deja pasar muy poco gradiente.
- **ReLU** entrega 0 si la entrada es negativa y la propia entrada si es positiva: **no tiene techo**. No se satura
  por arriba, pero si la entrada siempre es negativa la neurona queda **muerta**: nunca se activa y nunca aprende.

## 2. Cómo se hizo (para que sea justo)

| Paso | Detalle |
|---|---|
| Entrenamiento | 5 redes × 3 marchas × **3 semillas** (9900, 9901, 9902) = **45 entrenamientos** desde cero. La semilla cambia los pesos iniciales y la aleatoriedad; con 3 se ve si un resultado es suerte o es la red. |
| Pasos | Trote 3 M; galope 5 M; carrera en **dos etapas como en la tesis**: 3 M con el actuador "ciclo2" y 500 000 más con el actuador ajustado a la carrera. |
| Copias | Cada 100 000 pasos se guarda una copia de la red (cada 50 000 en la etapa 2 de la carrera). |
| Selección | Cada copia se prueba en 20 episodios y se elige la mejor de cada semilla. |
| **Confirmación** | La mejor copia se prueba en **60 episodios nuevos** que nunca se usaron. La política de la tesis se prueba en esos mismos 60 episodios. |
| Viabilidad | Un episodio es viable si se cumplen las cuatro condiciones: no cae, avanza ≥ 90 % de la marcha nominal, se desvía < 0,5 m (o menos que la nominal) y no se inclina > 15°. Es el mismo criterio de la tesis. |
| Convergencia | Momento en que la media móvil de 100 episodios de la recompensa entra y se queda en ±2 % de su valor final. |
| Equipo | i5-13420H (12 hilos), 12 entrenamientos a la vez, ~10 h en total. |

Simulación: MuJoCo con el modelo de servos identificado en el robot real.

## 3. Resultados: cuadro comparativo

![Mapa de viabilidad](graficas/03_mapa_viabilidad.png)

| Marcha | Tesis | base | a1 | a3 | a4 | a5 | **Mejor** |
|---|---|---|---|---|---|---|---|
| **Trote** | 51,7 % | 84,4 ± 12,4 | 61,7 ± 4,9 | 59,4 ± 14,9 * | 83,3 ± 22,4 | **85,6 ± 20,4** | base / a4 / a5 (empate) |
| **Galope** | 33,3 % | 55,6 ± 7,9 | 72,2 ± 22,9 | 0,0 | 68,3 ± 12,1 | **80,0 ± 11,8** | **a5** |
| **Carrera** | 95,0 % | 43,9 ± 38,7 | **97,8 ± 3,2** | 8,9 ± 10,3 | 93,9 ± 8,6 | 69,4 ± 43,2 | **a1** |
| **Media** | 60,0 % | 61,3 | 77,2 | 22,8 | **81,8** | 78,3 | **a4** |
| **Peor semilla** | — | 5,0 | 41,7 | 0,0 | **51,7** | 8,3 | **a4** |

\* a3 no aprendió el trote: camina igual que la marcha nominal (1,33 m frente a 1,35 m de avance; 0,74 m frente a 0,74 m
de desvío). En trote la nominal no se cae, así que "no hacer nada" ya da 40–70 % con este criterio.

### Tiempo de convergencia

| Marcha | base | a1 | a3 | a4 | a5 | Más rápida |
|---|---|---|---|---|---|---|
| Trote | **1,40 M (0,83 h)** · 3/3 | 2,05 M (1,26 h) · 3/3 | no · 0/3 | 1,72 M (0,99 h) · 3/3 | 2,16 M (1,24 h) · 3/3 | **base** |
| Galope | no · 0/3 | 3,62 M (2,21 h) · 2/3 | no · 0/3 | 3,72 M (2,26 h) · 1/3 | **3,51 M (2,17 h)** · 2/3 | **a5** |
| Carrera | 2,05 M (1,27 h) · 3/3 | 1,41 M (0,88 h) · 3/3 | no · 0/3 | **0,78 M (0,48 h)** · 3/3 | 0,78 M (0,52 h) · 3/3 | **a4** |

M = millones de pasos; "3/3" = cuántas semillas convergieron; horas de reloj con 12 entrenamientos a la vez.

### La media no lo dice todo: cada semilla

![Cada semilla](graficas/05_semillas.png)

- **a1 en carrera:** las 3 semillas están juntas, entre 93 y 100 %, así que es una red **fiable**.
- **base y a5 en carrera:** una semilla da ~97–100 % y otra cae a 5–8 %, así que dependen de la suerte.
- **a4:** es la única red cuyas semillas nunca bajan del 50 %.

![Resumen con la tesis](graficas/06_resumen_viabilidad.png)

## 4. Resultados por marcha

### Trote

![Recompensa trote](graficas/07_recompensa_trote.png)

- base, a4 y a5 quedan en ~85 %, frente al 51,7 % de la tesis. La diferencia entre ellas es menor que la variación
  entre semillas: es un **empate**.
- **base** aprende primero (0,83 h). Las redes con ReLU de entrada (a4, a5) arrancan más tarde y luego alcanzan a
  base.
- **Cómo camina:** avanza 1,6–1,9 m (la nominal, 1,35 m) y se desvía solo 0,24–0,30 m (la nominal, 0,74 m).
- **a3** (línea verde) apenas mejora: su actor no aprende (ver sección 5).

### Galope

![Recompensa galope](graficas/08_recompensa_galope.png)

- La marcha nominal de galope **no avanza** (−0,02 m) y se cae 3 de cada 60 veces, así que la red tiene que aprender
  mucho.
- **a5** es la mejor (80 %), seguida de **a1** (72 %) y **a4** (68 %). Las cuatro redes que aprenden duplican o casi
  triplican a la tesis (33 %).
- base y a4 son las que **más avanzan** (2,3 y 1,9 m), pero se desvían 0,6–0,8 m de lado. Eso les baja la viabilidad.
- **a3** da 0 % en las 3 semillas: no aprende nada.

### Carrera

![Recompensa carrera](graficas/09_recompensa_carrera.png)

- La nominal de carrera con el actuador ajustado **se cae en 45 de 60 episodios**.
- **a1** (97,8 %) y **a4** (93,9 %) igualan o superan a la tesis (95 %). a4 y a5 convergen en la mitad de pasos que
  base.
- base y a5 tienen una semilla que se queda en 5–8 %.

## 5. Por qué: tanh, ReLU y el crítico

Para explicar los resultados se midió **dentro de cada red** cómo se reparte el aprendizaje entre actor y crítico.
Cada red se analizó al nacer, a los 100 000 pasos y al final, haciendo el mismo cálculo que hace PPO en una
actualización (script `diagnostico_porque.py`).

### 5.1 El "presupuesto" de gradiente

En cada actualización, PPO suma el gradiente del actor y el del crítico. Luego **recorta el total** para que no pase
de 0,5 (`max_grad_norm`), lo que evita saltos bruscos. El problema es que el recorte es **compartido**:

```
gradiente total = actor (~0,5)  +  crítico (de ~100 a ~1 000 000)
si el total es mayor que 0,5 → todo se multiplica por 0,5 / total
```

- **Si el crítico se equivoca mucho**, su gradiente es enorme, el factor de recorte es diminuto y **el actor recibe
  casi nada**.
- Además, el optimizador Adam ignora los gradientes por debajo de ~0,00000001: el actor **no se mueve**.

En este robot las recompensas son grandes (hasta −30 000 por episodio en galope), así que al principio **todas** las
redes tienen el crítico muy equivocado. El aprendizaje es una carrera: el actor solo empieza a aprender cuando el
crítico baja su error lo suficiente para dejarle parte del presupuesto.

![Presupuesto de gradiente](graficas/04_presupuesto_gradiente.png)

- **Izquierda:** el gradiente del crítico de **a3** (verde) es de 300 000 a 1 200 000 en trote y galope; el de las
  demás redes, de 150 a 4 000.
- **Derecha:** al actor de a3 le queda el **0,2 %** (galope) y el **1,4 %** (trote) de un paso normal. A las demás
  redes les queda 76–100 %.

### 5.2 Por qué ReLU dispara el gradiente del crítico

- **tanh tiene techo.** La última capa del crítico termina saturada: entre el 80 y el 100 % de sus neuronas quedan
  pegadas a ±1 en base, a1, a4 y a5. Como la salida no puede crecer, el gradiente del crítico queda acotado.
- **ReLU no tiene techo.** Si los pesos crecen, la salida y el gradiente crecen con ellos. En a3, el gradiente del
  crítico **sube** de 5 000 (al nacer) a 1 200 000 (al final).
- Además, entre el **30 y el 45 %** de las neuronas de la segunda capa del crítico de a3 **murieron**.

**Prueba de que el actor de a3 nunca aprendió**, en galope:

| | base | a3 |
|---|---|---|
| Cambio del actor entre actualizaciones (KL) | ~0,007 | ~0,00000002 |
| Exploración del actor (desviación) | 1,00 → 0,93 | 1,00 → **1,0002** (igual que al nacer) |
| Tamaño de la acción media | 1,4 | 0,03 (casi cero) |

Esto se ve en las gráficas de dinámica: la línea verde de a3 queda plana en todo el entrenamiento.

![Dinámica galope](graficas/11_dinamica_galope.png)

### 5.3 Prueba de control: con recompensas pequeñas, a3 sí aprende

Si la causa es el tamaño de la recompensa, a3 debería aprender cuando la recompensa es pequeña. Eso pasa en la
**etapa 1 de la carrera**, donde las recompensas son ~25 veces menores (el error inicial del crítico es ~130; en
galope, ~3 300):

- a3 recibe el **99,5 %** del paso normal;
- su exploración baja de 1,0 a 0,72, igual que las demás;
- con el actuador de esa etapa camina en el **90 / 40 / 90 %** de los episodios (según la semilla).

![Dinámica carrera](graficas/12_dinamica_carrera.png)

Así que **el problema no es ReLU en sí**, sino la combinación de tres cosas:

1. un crítico sin techo (ReLU);
2. recompensas de miles;
3. un recorte de gradiente compartido.

Aun aprendiendo, el crítico ReLU de a3 es el que peor estima: su error es 20–50 veces mayor que el de las redes que
cierran con tanh.

### 5.4 Se intentó arreglar a3 escalando la recompensa

Con `VecNormalize`, la recompensa se divide para que sea pequeña. a3 empezó a aprender, pero **aprendió a caerse
antes**: episodios de ~66 pasos frente a ~340. Al escalar, caerse dejaba de ser tan caro. Se descartó.

## 6. Por qué cada red quedó donde quedó

| Red | Resultado | Por qué |
|---|---|---|
| **base** 64t-64t | Buena en trote, floja en galope (56 %), irregular en carrera | Sin problema de gradiente, pero **poca capacidad**: con 64 neuronas no logra la corrección grande que piden galope y carrera. En trote basta una corrección pequeña, por eso ahí empata con las mejores y converge primero. |
| **a1** 128t-64t-32t | La mejor y más pareja en carrera (97,8 %), 72 % en galope, floja en trote (62 %) | Más capacidad y todo tanh, así que el crítico queda acotado desde el principio y el error baja rápido. **No se pudo explicar** su 62 % en trote: las medidas de saturación no lo confirman. |
| **a3** 64r-64r | 0 % galope, no aprende trote, 9 % carrera | El crítico ReLU sin techo se lleva todo el presupuesto de gradiente y el actor queda congelado (sección 5). En carrera aprende la etapa 1, pero cae al 9 % en la etapa 2; **la causa de esa caída no se midió**. |
| **a4** 128r-64t | **La más robusta**: 81,8 % de media, ninguna semilla < 51,7 % | La capa ReLU ancha da capacidad sin saturarse, y el **cierre tanh** acota el crítico. A cambio, arranca más tarde en galope (el actor empieza a cambiar hacia ~3 M pasos, frente a ~1 M en base). |
| **a5** 128r-64r-32t | La mejor en galope (80 %) y en trote (85,6 %), irregular en carrera | La misma idea que a4 con una capa más: en galope logra el crítico más preciso (5 veces menos error que base). Una semilla de carrera falla (8 %). |

## 7. Conclusiones y regla para redes futuras

1. **La red de la tesis se puede mejorar mucho en las marchas difíciles:**
   - galope: 33 → 80 % (a5);
   - trote: 52 → ~85 % (base, a4 o a5 reentrenadas con 3 semillas).
2. **Ninguna red es la mejor en todo:**
   - para trote basta la red base;
   - galope y carrera necesitan **más capacidad** (128 neuronas o 3 capas).
3. **La más fiable en conjunto es a4 (128 ReLU → 64 tanh).**
4. **Un crítico todo ReLU no sirve con recompensas grandes y recorte de gradiente.**

**Regla para las próximas redes** (por ejemplo, el proyecto multiagente):

- primeras capas **anchas con ReLU** (≥ 128);
- **última capa oculta tanh**, sobre todo en el crítico;
- al principio, revisar la KL del actor: si se queda por debajo de 0,000001, el actor no está aprendiendo;
- usar siempre **≥ 3 semillas**.

## 8. Límites

- **Pocas semillas.** Con 3 semillas y desviaciones de 10–40 puntos, las diferencias menores de ~15 puntos (el
  empate del trote) no son significativas.
- **Solo simulación.** Todo es en MuJoCo con el actuador medido; **no se probó en el robot físico**.
- **Causa medida, no comprobada.** La causa del fallo de a3 se **midió** (gradientes, saturación, KL), pero no se
  comprobó cambiando el recorte (`max_grad_norm`). Ese sería el siguiente experimento.
- **La tesis no es una semilla al azar.** Su política salió de una selección entre varias campañas, así que no es
  exactamente comparable con una sola semilla.

## 9. Simulaciones en MuJoCo: cada red caminando

Cada red se muestra caminando **1 minuto** en el piso de MuJoCo, sin aleatorización. Se usa la mejor copia de la semilla con más viabilidad.

**Ojo:** es **una sola corrida**, sin perturbaciones. La medida confiable sigue siendo la viabilidad en 60 episodios con aleatorización (sección 3). Estas simulaciones sirven para **ver** cómo camina cada red.

- **Videos individuales:** `simulaciones/<marcha>/<marcha>_<red>.mp4`, con un rótulo de marcha, red, semilla y viabilidad.
- **Comparativos:** `simulaciones/comparacion_<marcha>.mp4`, con las 5 redes a la vez.
- **Medidas:** `simulaciones/<marcha>/resultados.csv`.

En las tablas, la **deriva** es cuánto se desvía de lado en el minuto completo y **viabilidad** es la de 60 episodios.

### Trote

![Trote: las 5 redes a la vez](simulaciones/vista_trote.gif)

| Red | Semilla | Viabilidad | Avance en 1 min | Deriva lateral | Inclinación máx. | Caídas | Video |
|---|---|---|---|---|---|---|---|
| base 64t-64t | 9900 | 98,3 % | 5,14 m | 0,22 m | 7,0° | 0 | [ver](simulaciones/trote/trote_base.mp4) |
| a1 128t-64t-32t | 9902 | 66,7 % | 2,53 m | **3,82 m** | 11,3° | 0 | [ver](simulaciones/trote/trote_a1.mp4) |
| a3 64r-64r | 9900 | 70,0 % | **0,23 m** | 3,42 m | 11,5° | 0 | [ver](simulaciones/trote/trote_a3.mp4) |
| a4 128r-64t | 9900 | 100 % | 5,32 m | 0,38 m | 9,8° | 0 | [ver](simulaciones/trote/trote_a4.mp4) |
| **a5 128r-64r-32t** | 9900 | 100 % | **6,42 m** | 0,30 m | 9,7° | 0 | [ver](simulaciones/trote/trote_a5.mp4) |

**Por qué:**
- **base, a4 y a5 caminan derecho y rápido** (5–6,4 m con menos de 0,4 m de desvío). Es el empate de la sección 3: en trote basta una corrección pequeña y las tres la aprenden. a5 avanza más porque su capa extra le da más capacidad para afinar la corrección.
- **a1 avanza, pero se va de lado** (3,8 m en un minuto: camina en curva). Eso explica su viabilidad baja (62 %): el criterio exige desviarse menos de 0,5 m.
- **a3 casi no avanza y se desvía.** Su actor no aprendió: el crítico ReLU se lleva el presupuesto de gradiente (sección 5).

### Galope

![Galope: las 5 redes a la vez](simulaciones/vista_galope.gif)

| Red | Semilla | Viabilidad | Avance en 1 min | Deriva lateral | Inclinación máx. | Caídas | Video |
|---|---|---|---|---|---|---|---|
| base 64t-64t | 9900 | 66,7 % | **8,60 m** | 0,78 m | 9,6° | 0 | [ver](simulaciones/galope/galope_base.mp4) |
| a1 128t-64t-32t | 9902 | 96,7 % | 1,53 m | 0,56 m | **5,7°** | 0 | [ver](simulaciones/galope/galope_a1.mp4) |
| a3 64r-64r | 9900 | 0 % | **−0,23 m** | 0,56 m | **26,5°** | 0 | [ver](simulaciones/galope/galope_a3.mp4) |
| a4 128r-64t | 9900 | 85,0 % | 2,01 m | **3,28 m** | 10,1° | 0 | [ver](simulaciones/galope/galope_a4.mp4) |
| **a5 128r-64r-32t** | 9901 | 88,3 % | 5,06 m | **0,31 m** | 10,5° | 0 | [ver](simulaciones/galope/galope_a5.mp4) |

**Por qué:**
- **a5 es el mejor equilibrio:** avanza 5 m casi derecho (0,31 m). Por eso es la mejor red de galope (80 % de media). Sus capas ReLU anchas le dan capacidad, y el cierre tanh mantiene acotado al crítico.
- **base es la que más avanza (8,6 m), pero se desvía 0,78 m.** Pasa el límite de 0,5 m, y por eso su viabilidad se queda en 56–67 %. Aprende a correr, pero no a mantener la dirección: le falta capacidad para las dos cosas a la vez.
- **a1 es la más estable** (solo 5,7° de inclinación), pero lenta. Prioriza no caerse sobre avanzar.
- **a4 en esta corrida camina en curva** (3,3 m de desvío). En los 60 episodios aleatorios da 85 % con esta semilla, así que una corrida sola puede engañar; por eso se evalúa con 60.
- **a3 retrocede y se inclina 26,5°.** Sin corrección aprendida, el galope nominal no avanza. Es su 0 % de viabilidad.

### Carrera

![Carrera: las 5 redes a la vez](simulaciones/vista_carrera.gif)

| Red | Semilla | Viabilidad | Avance en 1 min | Deriva lateral | Inclinación máx. | Caídas | Video |
|---|---|---|---|---|---|---|---|
| **base 64t-64t** | 9900 | 96,7 % | **4,03 m** | **0,17 m** | 8,4° | 0 | [ver](simulaciones/carrera/carrera_base.mp4) |
| a1 128t-64t-32t | 9900 | 100 % | 2,33 m | 0,76 m | 7,9° | 0 | [ver](simulaciones/carrera/carrera_a1.mp4) |
| a3 64r-64r | 9900 | 23,3 % | **−0,11 m** | 0,56 m | 13,2° | 0 | [ver](simulaciones/carrera/carrera_a3.mp4) |
| a4 128r-64t | 9900 | 100 % | 3,48 m | 0,75 m | 13,7° | 0 | [ver](simulaciones/carrera/carrera_a4.mp4) |
| a5 128r-64r-32t | 9900 | 100 % | 3,48 m | 0,75 m | 13,7° | 0 | [ver](simulaciones/carrera/carrera_a5.mp4) |

**Por qué:**
- **Aquí se ve la mejor semilla de cada red.** Por eso base (96,7 %) se ve muy bien, aunque su media es 44 %: sus otras dos semillas fallan (sección 3, figura de semillas). En carrera la red de la tesis depende mucho de la suerte.
- **a4 y a5 hacen exactamente lo mismo.** No es un error: las dos aprendieron la misma corrección, todos los servos al límite (±0,08 rad) con los mismos signos. Sin aleatorización eso da la misma trayectoria. Las correcciones aplicadas se compararon paso a paso: son idénticas, y solo difieren en las coxas, que el robot no mueve. Esto sugiere que en carrera el límite de ±0,08 rad es estrecho: las redes "empujan" hasta el tope.
- **a1 es la más pareja entre semillas** (media 97,8 %). En esta corrida se desvía 0,76 m, pero en los 60 episodios aleatorios cumple.
- **a3 aprendió en la etapa 1, pero no en la 2** (sección 6): aquí no avanza.

## 10. Archivos, presentación y cómo reproducir

| Qué | Dónde |
|---|---|
| Esta explicación y sus figuras | `11_Extension_Ablacion_Arquitecturas/` (`graficas/` y `figuras_extension.py`) |
| **Presentación corta** | [`presentacion/Ablacion_arquitecturas.pptx`](presentacion/Ablacion_arquitecturas.pptx) y [`.pdf`](presentacion/Ablacion_arquitecturas.pdf) |
| Datos, políticas entrenadas y scripts del experimento | [`06_Aprendizaje_PPO/entrenamiento_real_20261016/ablacion_arquitecturas_20261217/`](../06_Aprendizaje_PPO/entrenamiento_real_20261016/ablacion_arquitecturas_20261217/README.md) |
| Definición de las redes | [`06_Aprendizaje_PPO/entrenamiento_real_20261016/arquitecturas.py`](../06_Aprendizaje_PPO/entrenamiento_real_20261016/arquitecturas.py) |
| **Ver las 5 redes caminando en MuJoCo** (1 min cada una, con rótulo) | `.venv-mujoco/bin/python 11_Extension_Ablacion_Arquitecturas/ver_arquitecturas_mujoco.py` (con `--video carpeta` las graba en .mp4) |
| Mejor política de cada red y semilla | `…/ablacion_arquitecturas_20261217/<marcha>_<red>/semilla_<s>/mejor/policy.zip` |

```bash
cd 06_Aprendizaje_PPO/entrenamiento_real_20261016
PARALELO=12 setsid bash ablacion_arquitecturas_20261217/cola_ablacion.sh                       # 45 entrenamientos (~10 h)
../../.venv-mujoco/bin/python -I ablacion_arquitecturas_20261217/analizar_ablacion.py          # tablas y gráficas
../../.venv-mujoco/bin/python -I ablacion_arquitecturas_20261217/diagnostico_porque.py --procesos 12   # el porqué
cd ../../11_Extension_Ablacion_Arquitecturas && ../.venv-mujoco/bin/python figuras_extension.py # figuras de esta sección
# Ver una red caminando en MuJoCo (ejemplo: galope con a5):
cd ../06_Aprendizaje_PPO/entrenamiento_real_20261016
../../.venv-mujoco/bin/python ver_politica_mujoco.py ablacion_arquitecturas_20261217/galope_a5/semilla_9901 --segundos 60
```

Gráficas adicionales en `graficas/`:
- `10_dinamica_trote.png`;
- `13`–`15`: viabilidad de cada copia intermedia a lo largo del entrenamiento.
