# Fase 0: rendimiento de la simulación en este PC (MuJoCo en la CPU)

**Decisión (23-dic-2026):** se trabaja con lo ya instalado (`.venv-mujoco`: MuJoCo 3.9, PyTorch, Stable-Baselines3,
Gymnasium), en la CPU de 12 hilos. No se instala nada nuevo. Con 12 procesos la simulación da ~15 700 pasos de control
por segundo, suficiente: un entrenamiento de 30 M de pasos tardaría ~1 h de simulación (más el costo de la red).
MAPPO se programa en PyTorch dentro del proyecto. Gazebo (ROS 2) queda para mostrar el robot al final.

Medido con `codigo/fase0/medir_cpu.py`, 8 s por prueba, modelo `nova_sm3_real.xml`, control a 50 Hz (10 pasos de física por paso de control). Solo física y rayos; la red neuronal y PPO restan velocidad.

| Procesos | Rayos de profundidad (16) | Pasos de control/s |
|---|---|---|
| 1 | no | 2,323 |
| 1 | sí | 2,010 |
| 4 | no | 7,627 |
| 4 | sí | 6,988 |
| 8 | no | 14,528 |
| 8 | sí | 13,460 |
| 12 | no | 15,738 |
| 12 | sí | 14,274 |

## Estimación de tiempos de entrenamiento (con la mitad de la velocidad medida, por la red y PPO)

| Pasos de control | Horas |
|---|---|
| 10 M | 0.4 |
| 30 M | 1.1 |
| 100 M | 3.5 |

## Prueba de MJX en la GPU (29-dic-2026)

Se instaló JAX 0.6.2 + MJX 3.9.0 en un entorno aparte (`.venv-mjx`, 5,9 GB) y se midió con
`codigo/fase0/medir_mjx.py` en la RTX 3050 de 6 GB (portátil): solo física, 1 paso de control = 10 de física.
La CPU estaba ocupada con un entrenamiento; la medición es de la GPU (una sola llamada por paso de control).

| Variante | 128 robots | 512 | 1 024 | 2 048 | 4 096 |
|---|---|---|---|---|---|
| original (choques entre todas las piezas) | 232 | 229 | 225 | 154 | 150 |
| solo pies y cuerpo chocan con el piso | 2 078 | 5 432 | **6 060** | 3 494 | 3 366 |
| igual, con terreno irregular (hfield 64×64) | 1 804 | 2 463 | 1 867 | 1 783 | 2 188 |

- `mjx.ray` funciona (12 rayos por robot, ~132 000 robots/s), pero no cambia la conclusión.
- **Decisión: seguir en la CPU.** En el mejor caso MJX da ~6 000 pasos/s, menos de la mitad de los ~15 700 de la
  CPU con 12 procesos, y con terreno irregular ~2 000. La meta para migrar era ≥ 10×. La GPU de este PC es demasiado
  pequeña para que MJX compense. Se reconsideraría solo con una GPU de escritorio mayor.
