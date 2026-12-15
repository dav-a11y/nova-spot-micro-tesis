# Nova Spot Micro — locomoción de un robot cuadrúpedo con aprendizaje por refuerzo

Repositorio de la tesis sobre el robot cuadrúpedo **Nova Spot Micro**. Se entrenaron con PPO seis marchas
(gateo, paso, trote, carrera, galope y pace), además de levantarse y acostarse. Se entrenó en MuJoCo con un
modelo ajustado al robot real y luego se probaron las marchas en el robot físico, suspendido de una barra.

- **Informe final de la tesis (entregable):** [`01_Documentos/Tesis/Tesis_Nova_Spot_Micro.pdf`](01_Documentos/Tesis/Tesis_Nova_Spot_Micro.pdf)
- **Video de evidencia:** <https://www.youtube.com/watch?v=IaDDU7bV1ag>
- **Interfaz gráfica para reproducir las marchas:** [`08_Interfaz_grafica/`](08_Interfaz_grafica/README.md)

![Trote con la política PPO en MuJoCo](09_Videos/gif/mujoco_trote_ppo_v32.gif)

## Resultados

| Marcha | Política elegida | Viabilidad en simulación | Parecido robot–simulación |
|---|---|---|---|
| Gateo | v27, semilla 7013 | 100 % | 90 % |
| Paso | v24, semilla 4109 | 100 % | 85 % |
| Carrera | v32, semilla 9301 | 95 % | 83 % |
| Galope | v32, semilla 9407 | 60 % | 82 % |
| Trote | v32, semilla 9209 | 60 % | 80 % |
| Pace | v34, semilla 9517 | 100 % | no medido |
| Levantarse / acostarse | 2 políticas (solo simulación) | 98 % / 100 % | — |

El detalle de cada política está en [`05_Locomocion/`](05_Locomocion/README.md) y en
[`06_Aprendizaje_PPO/`](06_Aprendizaje_PPO/README.md).

## Cómo está organizado

| Carpeta | Qué contiene |
|---|---|
| [`01_Documentos/`](01_Documentos/README.md) | **Informe final de la tesis** (PDF y fuente LaTeX), anteproyecto, presentaciones de la sustentación y modelo matemático. |
| [`02_Hardware/`](02_Hardware/README.md) | Robot físico: **firmware y sistemas embebidos** (Arduino Uno, protocolo serie, protecciones; Raspberry Pi), esquemáticos KiCad y caracterización de servos y medidas. |
| [`03_ROS2/`](03_ROS2/README.md) | Paquetes ROS 2 Humble: modelo del robot (URDF y MJCF) y controlador de marchas con supervisor de seguridad. |
| [`04_Simulacion/`](04_Simulacion/README.md) | MuJoCo y Gazebo: gemelo digital, equivalencia entre simuladores, contactos y perturbaciones. |
| [`05_Locomocion/`](05_Locomocion/README.md) | **Modos de locomoción:** las seis marchas, su diseño y ajuste, y levantarse/acostarse. |
| [`06_Aprendizaje_PPO/`](06_Aprendizaje_PPO/README.md) | **Algoritmo de aprendizaje:** entrenamiento PPO residual, campañas, políticas elegidas y gráficas de convergencia. |
| [`07_Robot_real/`](07_Robot_real/README.md) | Pruebas en el robot: 5 cámaras sincronizadas, grabaciones de cada caminata, diagnóstico y protocolos. |
| [`08_Interfaz_grafica/`](08_Interfaz_grafica/README.md) | Panel web para elegir la marcha y hacerla caminar (simulado o en el robot) y visor 3D del robot. |
| [`09_Videos/`](09_Videos/README.md) | Enlace al video de YouTube y animaciones cortas. |
| [`10_Historial/`](10_Historial/README.md) | Bitácora diaria (`CONTINUIDAD.md`), informes de sesiones, curso y seguimiento con el profesor. |

En la raíz solo quedan este README, `requirements.txt`, `entorno.sh` (carga ROS 2 y el entorno de Python), `abrir_interfaz.sh` (abre la interfaz gráfica),
`CLAUDE.md` e `index.html` (página de progreso).

## Cómo replicar el proyecto

Se usó **Ubuntu 22.04**, **Python 3.10**, **ROS 2 Humble**, **Gazebo Harmonic** y **MuJoCo 3.9**.

### 0. Requisitos previos (instalar antes)

Con lo básico ya se puede ver la simulación, las marchas con PPO, levantarse y acostarse, el entrenamiento y la
interfaz gráfica. El resto se instala solo si se va a usar esa parte.

| Para qué | Qué instalar | Cómo |
|---|---|---|
| **Todo (básico)** | Ubuntu 22.04, Git, Python 3.10 con `venv` | `sudo apt install git python3.10 python3.10-venv python3-pip curl` |
| ROS 2 y Gazebo (`03_ROS2/`) | ROS 2 Humble, Gazebo Harmonic y el puente `ros-humble-ros-gzharmonic` | [Instalar ROS 2 Humble](https://docs.ros.org/en/humble/Installation/Ubuntu-Install-Debs.html) · [Instalar Gazebo Harmonic](https://gazebosim.org/docs/harmonic/ros_installation) · `sudo apt install python3-colcon-common-extensions ros-humble-ros-gzharmonic` |
| Robot físico (`02_Hardware/`, `07_Robot_real/`) | `arduino-cli` con el núcleo `arduino:avr`, y permiso para el puerto USB | [Instalar arduino-cli](https://arduino.github.io/arduino-cli/latest/installation/) · `arduino-cli core install arduino:avr` · `sudo usermod -aG dialout $USER` (cerrar sesión y volver a entrar) |
| Cámaras del robot | FFmpeg y v4l-utils | `sudo apt install ffmpeg v4l-utils` |
| Compilar la tesis (opcional, el PDF ya está) | TeX Live con `biber` | `sudo apt install texlive-full biber` |

### 1. Clonar e instalar

Descarga el proyecto completo e instala, en un entorno aparte, las librerías de Python con las versiones
exactas que se usaron (MuJoCo, PyTorch, stable-baselines3, etc.):

```bash
git clone https://github.com/dav-a11y/nova-spot-micro-tesis.git
cd nova-spot-micro-tesis
python3.10 -m venv .venv-mujoco
.venv-mujoco/bin/pip install -r 06_Aprendizaje_PPO/entrenamiento_real_20261016/politicas_elegidas_20261105/requirements.txt \
    --extra-index-url https://download.pytorch.org/whl/cpu
```

Ese `requirements.txt` fija las versiones exactas con que se entrenó. El de la raíz trae además `pyserial`,
`platformio` y `pytest`, para el robot y las pruebas.

### 2. Comprobar las políticas y repetir la viabilidad (MuJoCo)

```bash
PY=.venv-mujoco/bin/python 06_Aprendizaje_PPO/entrenamiento_real_20261016/politicas_elegidas_20261105/verificar.sh --rapido
PY=.venv-mujoco/bin/python 06_Aprendizaje_PPO/entrenamiento_real_20261016/politica_pace_20261106/verificar.sh --rapido
```

Comprueba con SHA-256 que las redes son las elegidas y las hace caminar en simulación. Con `--rapido` usa
4 episodios; sin la opción, 20 (pace: 60), y deben salir los valores de la tabla.

### 3. Ver una marcha en MuJoCo

```bash
cd 06_Aprendizaje_PPO/entrenamiento_real_20261016
../../.venv-mujoco/bin/python ver_politica_mujoco.py ppo_v10_robot/ppo_v32_trote_semilla_9209_650k
#   --video trote.mp4 para guardarla, --suspendido para verla colgada como el robot
```

### 4. Interfaz gráfica

Desde la carpeta del repositorio, un solo comando:

```bash
./abrir_interfaz.sh                    # arranca el panel y abre el navegador en http://localhost:8080
./abrir_interfaz.sh --serie /dev/ttyACM1   # si el Arduino está en otro puerto
```

En la página elige la marcha, el modo (nominal o PPO) y la duración. Sin el robot
conectado camina en modo **Simulado**.

### 5. Levantarse y acostarse

```bash
cd 05_Locomocion/levantarse_acostarse_20261202
../../.venv-mujoco/bin/python evaluar_postura.py levantarse ppo_levantarse/policy.zip --episodios 20
../../.venv-mujoco/bin/python ver_postura.py --modo ambos
```

### 6. ROS 2 (Gazebo y MuJoCo)

Ver [`03_ROS2/README.md`](03_ROS2/README.md). En resumen:

```bash
source /opt/ros/humble/setup.bash
colcon build --base-paths 03_ROS2 --symlink-install
source install/setup.bash
ros2 launch nova_gait_controller demo.launch.py          # gateo y paso nominales en Gazebo
```

### 7. Robot físico

1. Montar la electrónica de [`02_Hardware/`](02_Hardware/README.md) y cargar el firmware
   `02_Hardware/Firmware_y_sistemas_embebidos/movimiento_suspendido_11_servos/` en el Arduino Uno.
2. Con el robot **suspendido**, usar el panel en modo **Robot real** o ejecutar
   `06_Aprendizaje_PPO/entrenamiento_real_20261016/ejecutar_politica_robot.py`
   (ver [`07_Robot_real/`](07_Robot_real/README.md)).

### 8. Entrenar de nuevo

```bash
cd 06_Aprendizaje_PPO/entrenamiento_real_20261016
../../.venv-mujoco/bin/python entrenar_ppo_real.py --help
../../.venv-mujoco/bin/python entrenar_en_vivo.py        # el gateo entrenando en cámara lenta, con el actor y el crítico en pantalla
```

Los parámetros exactos de cada política están en su `metadata.json`.

### 9. Compilar la tesis

```bash
cd 01_Documentos/Tesis && ./compilar.sh      # necesita TeX Live con biber
```

## Qué no está en el repositorio

- **Videos de las cámaras.** Son pesados y en algunos aparecen personas. Están en el PC del laboratorio y en un
  disco externo; la evidencia pública es el video de YouTube.
- **Copias intermedias de los entrenamientos** (`intermedias/`, cientos de MB). Sí están la política final, su
  configuración y los registros de cada semilla.
- **Entornos y compilaciones locales:** `.venv*/`, `build/`, `install/`, `log/`.

## Ramas y etiquetas

| Nombre | Qué es |
|---|---|
| `main` | Versión final y organizada. |
| `politicas-elegidas-20261105`, `politica-pace-20261106` | Etiquetas con las políticas elegidas (organización anterior, todo en `Experimentos/`). |
| `gh-pages` | Página web de seguimiento. |
