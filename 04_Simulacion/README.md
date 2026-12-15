# 04 · Simulación (MuJoCo y Gazebo)

Trabajo de agosto y septiembre de 2026: el gemelo digital del robot, la equivalencia entre los dos simuladores y
la medición de contactos y estabilidad. Los modelos están en `03_ROS2/nova_sm3_description/`.

| Archivo o carpeta | Contenido |
|---|---|
| `documentacion/` | Gemelo digital configurable, equivalencia Gazebo–MuJoCo, contactos medidos y cierre de MuJoCo. |
| `analisis/`, `analisis_contactos/`, `analisis_movimiento/`, `analisis_mujoco/` | Análisis de cada ensayo: métricas por ciclo y contactos. |
| `campanas_mujoco/` | Campañas nominales en MuJoCo (`ejecutar_campana_mujoco.sh`, `resumir_campana_mujoco.py`). |
| `comparacion_*` | Comparaciones entre simuladores, cadencia y reproducibilidad. |
| `modelos_gemelo_generados/` | Variantes del modelo generadas por `generar_perfiles_gemelo.py` (`auditar_modelos_gemelo.py` las revisa). |
| `perturbaciones_nominales_20260902/`, `sensibilidad_nominal_20260901/` | Robustez de la marcha base ante empujones y cambios de parámetros. |
| `ejecutar_ensayo_gazebo.sh` | Graba un ensayo de Gazebo con `ros2 bag` y lo analiza (`analizar_gateo_rosbag.py`). |
| `visor_pose_inicial_3d.py` | Dibuja la postura inicial en 3D. |

Los scripts se ejecutan desde la raíz del repositorio, con `source entorno.sh` para los que usan ROS 2.
