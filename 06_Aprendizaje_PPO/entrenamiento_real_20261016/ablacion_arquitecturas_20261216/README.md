# Ablación de arquitecturas de red (16 y 17 de diciembre de 2026)

**Pregunta:** ¿mejora la viabilidad en simulación si se cambia la red del actor y del crítico? Se probó en las
tres marchas que no llegaban al 100 %: trote (60 %), galope (60 %) y carrera (95 %).

## Redes comparadas

Cada red se usa igual en el actor y en el crítico ([`../arquitecturas.py`](../arquitecturas.py)). La capa de
salida no cambia.

| Red | Capas ocultas | Parámetros (actor + crítico) |
|---|---|---|
| **base** | 64 tanh → 64 tanh (la de la tesis) | 12 121 |
| **a1** | 128 tanh → 64 tanh → 32 tanh (piramidal) | 27 001 |
| **a3** | 64 ReLU → 64 ReLU | 12 121 |
| **a4** | 128 ReLU → 64 tanh | 23 257 |
| **a5** | 128 ReLU → 64 ReLU → 32 tanh (piramidal) | 27 001 |

## Cómo se hizo

- **Todo igual salvo la red.** Las 15 redes se entrenaron **desde cero**, con la configuración de la campaña v33:
  modelo de servos ajustado por marcha, aleatorización, semilla 9900, 3 M de pasos (galope, 5 M) y una copia cada
  100 000 pasos ([`cola_ablacion.sh`](cola_ablacion.sh)). Las de la tesis, en cambio, continuaban políticas
  anteriores, y una red de otro tamaño no puede continuarlas.
- **Reproducible.** La red base del trote terminó con la misma recompensa que la v33 de noviembre (−277).
- **Viabilidad:** el criterio de `evaluar_viabilidad.py`. Se evaluó cada copia con los 20 episodios de la tesis
  (semillas 1001-1020). La mejor copia de cada red se **confirmó con 60 episodios nuevos** (semillas 1021-1080),
  igual que las políticas de la tesis. Esta es la columna que vale, porque no se usó para elegir.
- **Convergencia:** el criterio de `graficas_convergencia.py`. Es el primer punto desde el cual la media móvil de
  100 episodios ya no sale de una banda de ±2 % alrededor del valor final. Si cae en el último 20 % del
  entrenamiento, la red se declara no convergida. Las horas son de reloj, con 11 entrenamientos a la vez en el
  portátil.

## Resultados

Viabilidad confirmada con **60 episodios nuevos**:

| Red | Trote | Galope | Carrera |
|---|---|---|---|
| Política de la tesis (64-64 tanh, continuada) | 51,7 % | 33,3 % | **95,0 %** |
| base 64 tanh → 64 tanh | 98,3 % | 66,7 % | 0 % |
| a1 128 → 64 → 32 tanh | 63,3 % | 41,7 % | 0 % |
| a3 64 ReLU → 64 ReLU | 70,0 % | 0 % | 0 % |
| **a4 128 ReLU → 64 tanh** | **100 %** | **85,0 %** | 0 % |
| a5 128 ReLU → 64 ReLU → 32 tanh | **100 %** | 63,3 % | 0 % |

Convergencia de la recompensa:

| Red | Trote: pasos (horas) | Galope: pasos (horas) | Carrera: pasos (horas) |
|---|---|---|---|
| base | **1,28 M (0,67 h)** | no convergió | 0,35 M (0,20 h) |
| a1 | 2,35 M (1,51 h) | 3,74 M (2,36 h) | 0,53 M (0,33 h) |
| a3 | no convergió | no convergió | 0,59 M (0,37 h) |
| a4 | 1,47 M (0,94 h) | no convergió | 0,44 M (0,27 h) |
| a5 | 1,93 M (1,28 h) | no convergió | 0,57 M (0,37 h) |

Todo el detalle está en [`resumen.csv`](resumen.csv). La viabilidad de cada copia está en `viabilidad_<marcha>_<red>.txt`
y la confirmación en `confirmacion_<marcha>_<red>.txt`.

| | |
|---|---|
| ![](graficas/recompensa_trote.png) | ![](graficas/viabilidad_trote.png) |
| ![](graficas/recompensa_galope.png) | ![](graficas/viabilidad_galope.png) |
| ![](graficas/recompensa_carrera.png) | ![](graficas/viabilidad_carrera.png) |

En la viabilidad del trote, a4 y a5 coinciden en 100 % desde 1,7 M de pasos: la línea de a4 queda debajo de la de a5.

## Conclusiones

1. **La mejor red fue a4 (128 ReLU → 64 tanh).** Llegó al 100 % en trote y al 85 % en galope, contra 51,7 % y 33,3 % de
   las políticas de la tesis, y 98,3 % y 66,7 % de la red base entrenada igual.
2. **La última capa oculta debe ser tanh.** Las redes que terminan en tanh (base, a4, a5) aprendieron. Con ReLU en todas
   las capas (a3) no aprendió el galope (0 %) y empeoró el trote con el entrenamiento (de 70 % a 5 %).
3. **Ser piramidal no basta.** La piramidal toda tanh (a1) fue peor que la base: aprende más lento y pierde viabilidad al
   seguir entrenando. La piramidal con ReLU y cierre tanh (a5) iguala a la base en trote, pero no la supera en galope.
4. **Las redes grandes tardan más en converger.** En el trote, la base converge en 1,28 M de pasos, a4 en 1,47 M (+15 %)
   y a5 en 1,93 M. Pero las grandes terminan más viables.
5. **Entrenar desde cero con más pasos ya mejora el trote y el galope**, incluso con la red base (98 % y 67 %). Las
   políticas de la tesis venían de continuar entrenamientos cortos.
6. **La carrera desde cero no funciona con ninguna red.** Todas caen en el 100 % de los episodios. La recompensa
   "converge" muy rápido (−55) porque el robot cae en ~1,4 s: le conviene caer pronto. Ya pasó igual en la v33
   (−54), y es el mismo problema que se corrigió en el pace (ver `politica_pace_20261106/README.md`). Es un
   problema de la **recompensa**, no de la red. Para la carrera sigue valiendo la política de la tesis (95 %).

## Límites

- **Una sola semilla por red.** Diferencias como 85 % frente a 67 % en galope pueden cambiar con otra semilla.
- **El galope es inestable.** Su viabilidad sube y baja mucho de una copia a la siguiente: la mejor copia de a4
  (4,2 M) tiene vecinas al 0-25 %. Elegir bien la copia importa tanto como la red.
- **Solo simulación.** Ninguna de estas redes se probó en el robot.

**Siguiente paso:** repetir base, a4 y a5 en galope con 2 o 3 semillas más. Para la carrera, castigar la caída
antes de comparar redes.

## Reproducir

```bash
cd 06_Aprendizaje_PPO/entrenamiento_real_20261016
ablacion_arquitecturas_20261216/cola_ablacion.sh        # ~3,5 h de entrenamiento con 11 a la vez + ~6 min de evaluación
cd ablacion_arquitecturas_20261216 && ../../../.venv-mujoco/bin/python analizar_ablacion.py   # gráficas y resumen.csv
```

`<marcha>_<red>/semilla_9900/` guarda la política final (`policy.zip`), la mejor copia (`mejor/policy.zip`, con su
origen en `ORIGEN.txt`), `metadata.json`, `monitor.monitor.csv` (recompensa por episodio), `progress.csv` y
`training_trace.csv`. Las copias intermedias y `terminos.csv` (58 MB) quedan solo en el portátil.
