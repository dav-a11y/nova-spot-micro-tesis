# Ablación de arquitecturas de red PPO (17-dic-2026)

**Pregunta:** ¿qué red de actor y crítico aprende mejor cada marcha, y por qué?

Se compararon 5 redes en las 3 marchas cuya política de la tesis no llega al 100 % de viabilidad: trote 51,7 %,
galope 33,3 % y carrera 95 %. Cada red se entrenó desde cero con **3 semillas** (9900, 9901 y 9902), en total
**45 entrenamientos**. Se usó la misma recompensa, la misma configuración y los mismos pasos que en la tesis; solo
cambia la red.

Esta carpeta reemplaza la ablación del 16-dic, que usaba una sola semilla y entrenaba la carrera en una sola etapa.

## Las 5 redes

Actor y crítico usan las mismas capas, cada uno con su propia red. La capa de salida es lineal y no cambia.

| Red | Capas ocultas | Parámetros (actor) | Idea |
|---|---|---|---|
| **base** | 64 tanh → 64 tanh | 12 121 | La red de la tesis (la `MlpPolicy` por defecto de Stable-Baselines3) |
| **a1** | 128 tanh → 64 tanh → 32 tanh | 27 001 | Piramidal, todo tanh |
| **a3** | 64 ReLU → 64 ReLU | 12 121 | La base cambiando tanh por ReLU |
| **a4** | 128 ReLU → 64 tanh | 23 257 | Ancha con ReLU y cierre tanh |
| **a5** | 128 ReLU → 64 ReLU → 32 tanh | 27 001 | Piramidal con ReLU y cierre tanh |

Las redes están definidas en `../arquitecturas.py`. Se eligen con `entrenar_ppo_real.py --arquitectura a4`.

## Método

- **Entrenamiento:** se usó el mismo comando que en la tesis (`--completo --aleatorizar --lr 1e-4 --target-kl 0.03
  --n-steps 2048 --dt 0.03`, con los mismos pesos de recompensa por marcha; ver `cola_ablacion.sh`).
  - Trote: 3 M de pasos.
  - Galope: 5 M de pasos.
  - Carrera, en **dos etapas como la de la tesis**:
    1. 3 M de pasos con `actuadores_ciclo2.json`.
    2. 500 000 pasos más con `actuadores_carrera_articulacion.json`.
- **Selección:** se guardan copias intermedias cada 100 000 pasos (50 000 en la etapa 2 de carrera). Cada copia se
  evalúa con 20 episodios (semillas 1001–1020) y la mejor se copia en `<marcha>_<red>/semilla_<s>/mejor/`.
- **Confirmación:** la mejor copia de cada semilla se prueba en **60 episodios nuevos** (semillas 1021–1080).
  Las políticas de la tesis se probaron con esos mismos 60 episodios.
- **Criterio de viabilidad:** es el mismo de la tesis (`evaluar_viabilidad.py`). Un episodio es viable si se
  cumplen las cuatro condiciones:
  - el robot no cae;
  - avanza al menos el 90 % de lo que avanza la marcha nominal;
  - se desvía menos que la nominal o menos de 0,5 m;
  - no se inclina más de 15°.
- **Convergencia:** se aplica a la media móvil de 100 episodios de la recompensa. La red converge cuando esa media
  entra y se queda en una banda de ±2 % de su valor final. Si la estabilización ocurre en el último 20 % del
  entrenamiento, cuenta como "no convergió". En carrera se mide en la etapa 1.
- **Horas:** son horas de reloj con 12 entrenamientos a la vez en un i5-13420H.

## Resultados

Viabilidad en 60 episodios nuevos: media ± desviación de las 3 semillas.

| Marcha | Tesis | base | a1 | a3 | a4 | a5 |
|---|---|---|---|---|---|---|
| **Trote** | 51,7 % | 84,4 ± 12,4 | 61,7 ± 4,9 | 59,4 ± 14,9 ⚠ | 83,3 ± 22,4 | **85,6 ± 20,4** |
| **Galope** | 33,3 % | 55,6 ± 7,9 | 72,2 ± 22,9 | **0,0** | 68,3 ± 12,1 | **80,0 ± 11,8** |
| **Carrera** | 95,0 % | 43,9 ± 38,7 | **97,8 ± 3,2** | 8,9 ± 10,3 | 93,9 ± 8,6 | 69,4 ± 43,2 |
| Media de las 3 marchas | 60,0 % | 61,3 | 77,2 | 22,8 | **81,8** | 78,3 |
| Peor semilla | — | 5,0 | 41,7 | 0,0 | **51,7** | 8,3 |

⚠ El trote de a3 **no aprendió**: avanza y se desvía igual que la marcha nominal (1,33 m frente a 1,35 m; 0,74 m
frente a 0,74 m). Su viabilidad es la de la marcha nominal sin corregir. En trote la nominal no se cae, así que "no
hacer nada" ya da 40–70 %.

**Convergencia** (media de las semillas que convergieron):

| Marcha | base | a1 | a3 | a4 | a5 |
|---|---|---|---|---|---|
| Trote | **1,40 M pasos (0,83 h)** 3/3 | 2,05 M (1,26 h) 3/3 | no converge 0/3 | 1,72 M (0,99 h) 3/3 | 2,16 M (1,24 h) 3/3 |
| Galope | no converge 0/3 | 3,62 M (2,21 h) 2/3 | no converge 0/3 | 3,72 M (2,26 h) 1/3 | **3,51 M (2,17 h)** 2/3 |
| Carrera (etapa 1) | 2,05 M (1,27 h) 3/3 | 1,41 M (0,88 h) 3/3 | no converge 0/3 | **0,78 M (0,48 h)** 3/3 | **0,78 M (0,52 h)** 3/3 |

**Cómo camina** (mejor copia, 60 episodios, media de las semillas):

| Marcha | Red | Avance (m) | Deriva lateral (m) | Caídas / 60 | Inclinación máx. |
|---|---|---|---|---|---|
| Trote | nominal | 1,35 | 0,74 | 0 | — |
| | base / a4 / a5 | 1,57 / 1,64 / 1,90 | 0,24 / 0,30 / 0,25 | 0 | 9–11° |
| Galope | nominal | −0,02 | 0,08 | 3 | — |
| | a1 / a5 | 1,39 / 1,45 | 0,34 / 0,32 | 0 | 9,5° / 11,3° |
| | base / a4 | 2,28 / 1,85 | 0,81 / 0,60 | 0 | 15,4° / 12,2° |
| | a3 | −0,24 | 0,12 | 6,7 | 36,7° |
| Carrera | nominal | 0,06 | 0,17 | 45 | — |
| | a1 / a4 | 1,09 / 0,83 | 0,22 / 0,13 | 0 | 9,8° / 14,2° |
| | a3 | 0,19 | 0,33 | 37 | 39,2° |

En galope, base y a4 son las que más avanzan, pero se desvían más de 0,5 m. Eso es lo que les baja la viabilidad.

### Gráficas (`graficas/`)

| Archivo | Qué muestra |
|---|---|
| `resumen_viabilidad.png` | Barras con la viabilidad (60 episodios) por marcha y red; puntos = cada semilla; línea = tesis |
| `recompensa_<marcha>.png` | Curva de aprendizaje contra pasos y contra horas (media de 3 semillas, banda mín–máx) |
| `viabilidad_<marcha>.png` | Viabilidad de cada copia intermedia a lo largo del entrenamiento |
| `dinamica_<marcha>.png` | Lo que pasa dentro de PPO: KL del actor, error del crítico, varianza explicada y exploración |

## Cuál funciona mejor

- **Trote:** empate entre **base, a4 y a5** (83–86 %; la diferencia es menor que la variación entre semillas).
  **base** converge más rápido (0,83 h) y su peor semilla es la mejor de las tres (68 %). Todas superan a la tesis
  (51,7 %), salvo a3, que no aprende.
- **Galope:** **a5** (80 ± 12 %, la mejor peor semilla, 63 %). Le siguen a1 (72 %) y a4 (68 %). Las cuatro redes
  que aprenden duplican o casi triplican a la de la tesis (33 %).
- **Carrera:** **a1** (97,8 ± 3,2 %, las 3 semillas por encima del 93 %), seguida de a4 (93,9 %). Las dos igualan a
  la tesis (95 %). base y a5 dependen mucho de la semilla: una semilla de cada una cae al 5–8 %.
- **En conjunto:** **a4 (128 ReLU → 64 tanh)** tiene la mejor media (81,8 %) y es la única que no baja del 50 % en
  ninguna semilla de ninguna marcha. Además converge rápido en carrera (0,48 h). a5 y a1 están cerca en promedio,
  pero tienen semillas malas.
- **No hay una red que gane en todas las marchas.** Las tres mejores tienen dos cosas en común: son **más anchas
  que la base** (128 neuronas de entrada) y **terminan en tanh**.

## Por qué: tanh, ReLU y el crítico

Se midió dentro de cada red con `diagnostico_porque.py` (resultados en `diagnostico_red.csv` y
`dinamica_entrenamiento.csv`). Cada red se analizó al nacer, a los 100 000 pasos y al final, con un lote de 2048
pasos y el mismo cálculo que hace PPO en una actualización.

### 1. El recorte de gradiente reparte un "presupuesto" entre actor y crítico

PPO suma la pérdida del actor y 0,5 × el error del crítico, y recorta la norma **total** del gradiente a 0,5
(`max_grad_norm`). En este robot las recompensas son grandes: hasta −30 000 por episodio en galope. Por eso el
error del crítico empieza en millones. En ese momento el gradiente del crítico es ~5 000 y el del actor ~0,5. Tras
el recorte, al actor le llega una diezmilésima de su gradiente. Con Adam (eps = 1e-8), un gradiente de ~1e-9 casi
no mueve los pesos.

`factor_adam` mide qué fracción del paso normal da Adam a los pesos del actor (1 = paso normal, 0 = ninguno):

| Galope (mediana de 3 semillas) | Gradiente crítico al final | factor_adam a 100 k | factor_adam al final | Exploración del actor al final |
|---|---|---|---|---|
| base | 2 708 | 0,20 | **0,98** | 0,93 |
| a1 | 254 | 0,20 | **1,00** | 0,87 |
| **a3** | **1 193 887** | **0,004** | **0,002** | **1,000 (no se movió)** |
| a4 | 3 858 | 0,08 | **0,94** | 0,91 |
| a5 | 3 650 | 0,07 | **0,76** | 0,88 |

Así que el aprendizaje es una carrera: el actor solo empieza a aprender cuando el crítico reduce su error lo
suficiente para dejarle parte del presupuesto. En `dinamica_galope.png` se ve: la KL del actor sube justo cuando baja
el error del crítico.

### 2. ReLU no tiene techo; tanh sí

- **tanh** acota la salida de cada neurona entre −1 y 1. La última capa oculta del crítico termina **saturada**:
  entre el 80 y el 100 % de las neuronas quedan pegadas a ±1 en base, a1, a4 y a5. Con eso, el gradiente del crítico
  queda acotado y el error baja de 10⁷ a 10³–10⁴.
- **ReLU** no tiene techo: si los pesos crecen, la salida y el gradiente crecen con ellos. En a3 (todo ReLU), el
  gradiente del crítico **sube** de 5 000 a 1 200 000. Al actor le llega 0,2 % de un paso normal, su exploración se
  queda exactamente en 1,000 durante 5 M de pasos, su KL es ~1e-8 (las demás ~1e-2) y su acción media es ~0,03. Es
  decir, **el actor de a3 nunca aprendió**.
- Además, entre el 30 y el 45 % de las neuronas de la segunda capa del crítico de a3 **murieron**: nunca se
  activan, así que su gradiente es exactamente 0.

### 3. Prueba de control: con recompensas pequeñas, a3 sí aprende

En la etapa 1 de la carrera las recompensas son ~25 veces más pequeñas que en galope. El error inicial del crítico es
~130 (en galope, ~3 300). Ahí el recorte casi no le quita gradiente al actor, y **a3 sí aprende**:

- factor_adam de 0,63 a los 100 k pasos y 0,995 al final;
- exploración de 1,0 a 0,72;
- acción media de 2,6.

En `viabilidad_carrera_etapa1.csv` (actuador ciclo2, 20 episodios), a3 da 90 / 40 / 90 % según la semilla, mientras
que base y a1 dan 0 % (avanzan 0,5–0,8 m, menos que la nominal de 1,14 m).

Aun así, el crítico ReLU es el peor: termina con un error **20–50 veces mayor** que las redes con cierre tanh (45
frente a 1–2,6) y explica menos varianza (0,79 frente a 0,85–0,97). En la etapa 2, con el actuador ajustado, a3
baja a 9 %. **No se midió por separado por qué falla en la etapa 2.**

### 4. Por qué ReLU en la entrada y tanh en el cierre (a4, a5) funciona

- **Las capas ReLU anchas de entrada** (128) dan más capacidad: en galope, el error final del crítico de a5 es ~5
  veces menor que el de base (1 900 frente a 10 000; a4 queda igual que base, 10 900).
- **El cierre tanh** acota lo que llega a las capas lineales de salida y evita el problema de a3.
- **El costo:** el inicio es más lento. En galope, la KL del actor de a4 y a5 tarda en subir hasta ~3 M de pasos
  (base y a1, ~1 M), porque el gradiente del crítico ReLU al principio es mayor.
- **En carrera**, donde las recompensas son pequeñas, ese costo desaparece y a4/a5 convergen en 0,78 M pasos, la
  mitad que base.

### 5. Por qué ensanchar o profundizar ayuda en galope y carrera, pero no en trote

- **Trote:** casi funciona solo (la nominal no se cae). Basta una corrección pequeña, y la red base ya tiene
  capacidad suficiente.
- **Galope y carrera:** la nominal se cae o no avanza (galope −0,02 m; carrera 0,06 m con 45 caídas de 60). La red
  tiene que aprender una corrección grande y dependiente de la fase. Ahí las redes de 128 neuronas o de 3 capas
  superan a base.
- **a1 en trote** (todo tanh, 3 capas) aprende pero se queda en 62 %. Una explicación posible es que el gradiente se
  debilita al pasar por tres capas tanh seguidas. Las mediciones de saturación no la confirman: a5 satura igual o más
  en su capa final (84–91 % frente a 69–74 %). **Queda sin explicar.**

## Regla para las próximas redes (proyecto multiagente)

1. **Capas anchas de entrada con ReLU** (≥ 128 neuronas): más capacidad y sin saturación.
2. **Última capa oculta tanh**, en el actor y sobre todo en el crítico, siempre que la recompensa sea grande y se
   recorte el gradiente.
3. **Nunca un crítico todo ReLU con recompensas de miles.** Si se necesita, escalar la recompensa.
   - Normalizar con VecNormalize se probó y se descartó (17-dic): a3 empezó a aprender, pero aprendió a caerse
     antes (episodios de ~66 pasos frente a ~340), porque al escalar la recompensa caerse dejaba de ser tan caro.
4. **Mirar la KL del actor y el factor del gradiente al principio.** Si la KL se queda por debajo de 1e-6, el actor
   no está aprendiendo, aunque la recompensa "mejore".
5. **Usar al menos 3 semillas.** Con una sola, la carrera con base habría dado 97 % o 5 % según la semilla.

## Límites

- 3 semillas por red. Con desviaciones de 10–40 puntos, las diferencias de menos de ~15 puntos (trote: base, a4 y
  a5) no son significativas.
- Todo es en simulación (MuJoCo con el modelo de actuador medido). No se probó en el robot.
- No se probó con otro `max_grad_norm` ni con un crítico separado del recorte. Eso confirmaría la causa del punto 1
  por intervención; aquí se midió por observación.
- La política de la tesis viene de una selección entre varias campañas, así que no es una sola semilla comparable.

## Reproducir

```bash
cd 06_Aprendizaje_PPO/entrenamiento_real_20261016
PARALELO=12 setsid bash ablacion_arquitecturas_20261217/cola_ablacion.sh   # 45 entrenamientos + evaluación (~10 h)
../../.venv-mujoco/bin/python -I ablacion_arquitecturas_20261217/analizar_ablacion.py   # tablas y gráficas
../../.venv-mujoco/bin/python -I ablacion_arquitecturas_20261217/diagnostico_porque.py --procesos 12  # el porqué
```

La cola salta lo ya hecho, así que se puede relanzar si se corta.

## Archivos

| Archivo | Contenido |
|---|---|
| `cola_ablacion.sh` | Los 45 entrenamientos, la evaluación y la confirmación |
| `analizar_ablacion.py` → `analisis.txt`, `resumen.csv`, `resumen_semillas.csv` | Tablas por red y por semilla |
| `diagnostico_porque.py` → `diagnostico_red.csv`, `dinamica_entrenamiento.csv` | Autopsia de las redes |
| `viabilidad_<marcha>_<red>_<semilla>.csv` | Las copias intermedias, con 20 episodios cada una |
| `confirmacion_<marcha>_<red>_<semilla>.csv`, `confirmacion_<marcha>_tesis.csv` | La mejor copia y la tesis, con 60 episodios |
| `viabilidad_carrera_etapa1.csv` | Etapa 1 de la carrera con el actuador ciclo2 |
| `<marcha>_<red>/semilla_<s>/` | `policy.zip` final, `mejor/policy.zip`, `progress.csv` (pérdidas de PPO), `monitor.monitor.csv` |
