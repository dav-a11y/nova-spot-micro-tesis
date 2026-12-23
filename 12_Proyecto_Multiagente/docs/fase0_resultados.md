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
