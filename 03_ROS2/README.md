# 03 · ROS 2 Humble

Paquetes del espacio de trabajo y las pruebas del nodo supervisor.

| Carpeta o archivo | Contenido |
|---|---|
| `nova_sm3_description/` | Modelo del robot: URDF/xacro, modelo MuJoCo (`mujoco/nova_sm3.xml` y `nova_sm3_real.xml`, ajustado al robot real), mundos de Gazebo y lanzadores. |
| `nova_gait_controller/` | Máquina de marchas (gateo y paso nominales, `config/gaits.yaml`), cinemática, métricas, supervisor de seguridad, inyector de perturbaciones y nodo PPO residual. Pruebas en `test/`. |
| [`README_paquetes.md`](README_paquetes.md) | Guía detallada de los paquetes: lanzadores, tópicos, métricas y supervisor. |
| `documentacion/` | Estado de ROS 2 en el proyecto y pruebas del supervisor. |
| `pruebas_dinamicas_supervisor_20260902/`, `prueba_supervisor_referencia_invalida_20260901/`, `validacion_temporizador_20260814/`, `rosbag2/` | Resultados de las pruebas del supervisor y grabaciones de ROS 2. |

## Compilar y ejecutar

Hace falta ROS 2 Humble, Gazebo Harmonic con `ros-humble-ros-gzharmonic` y `gz_ros2_control`. Para MuJoCo
dentro de ROS 2 (`mujoco_demo.launch.py`) hace falta además `mujoco_ros2_control_plugins`, que en el proyecto se
compiló en un espacio de trabajo aparte (`~/nova_spot_ws`). Es opcional: sin él, `colcon build` termina con un
aviso, no compila el plugin de observaciones de MuJoCo y todo lo demás (Gazebo y pruebas) funciona.

```bash
source /opt/ros/humble/setup.bash
colcon build --base-paths 03_ROS2 --symlink-install      # desde la raíz del repositorio
source install/setup.bash
ros2 launch nova_gait_controller demo.launch.py           # Gazebo
ros2 launch nova_gait_controller mujoco_demo.launch.py    # MuJoCo (headless:=true sin ventana)
```

Pruebas (81, sin simulador):

```bash
cd 03_ROS2/nova_gait_controller && python3 -m pytest test
```

Las políticas PPO finales se entrenaron y evalúan en MuJoCo con Python (`06_Aprendizaje_PPO/`). En ROS 2 y
Gazebo corren las marchas nominales y el PPO residual de septiembre (`ppo_gazebo.launch.py`).
