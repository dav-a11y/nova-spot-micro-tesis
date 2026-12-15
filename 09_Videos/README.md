# 09 · Videos

- **Video de evidencia (YouTube):** <https://www.youtube.com/watch?v=IaDDU7bV1ag>

Los videos completos de las cámaras no están en el repositorio por su tamaño y porque en algunos aparecen
personas. Los datos de cada caminata sí están en `07_Robot_real/camaras/grabaciones/`.

## Animaciones (`gif/`)

| Archivo | Qué muestra |
|---|---|
| `gif/mujoco_trote_ppo_v32.gif` | MuJoCo: trote con la política PPO v32 (semilla 9209). |
| `gif/gazebo_gateo_nominal.gif` | Gazebo: gateo nominal del controlador ROS 2, sin red neuronal. |

Para generar un video nuevo de cualquier marcha:

```bash
cd 06_Aprendizaje_PPO/entrenamiento_real_20261016
../../.venv-mujoco/bin/python ver_politica_mujoco.py ppo_v10_robot/ppo_v34_pace_semilla_9517_1600k --video pace.mp4
```
