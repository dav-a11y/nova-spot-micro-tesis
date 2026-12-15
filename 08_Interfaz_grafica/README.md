# 08 · Interfaz gráfica

## Panel web ([`panel_web/`](panel_web/README.md))

Página que corre en el PC y se abre en el navegador, también desde el celular en la misma red.

Desde la raíz del repositorio:

```bash
./abrir_interfaz.sh                    # arranca el panel y abre el navegador en http://localhost:8080
```

Es lo mismo que lanzar el servidor a mano con el entorno `.venv-mujoco` (con `python3` del sistema falla,
porque falta `mujoco`) y abrir la dirección en el navegador:

```bash
.venv-mujoco/bin/python 08_Interfaz_grafica/panel_web/servidor_panel.py       # http://localhost:8080
.venv-mujoco/bin/python 08_Interfaz_grafica/panel_web/servidor_panel.py --serie /dev/ttyACM1
```

- Elige la marcha (gateo, paso, trote, carrera, galope o pace), el modo (nominal o PPO) y la duración.
- **Simulado:** reproduce la marcha y muestra el robot visto desde arriba con las patas en el aire, y el ángulo
  ordenado contra el medido. **Robot real** (con el Arduino conectado): hace caminar el robot y graba con las
  cámaras.
- Muestra los sensores, las cámaras en vivo y el código comentado de cada parte (firmware y Python).

## Visor 3D (`visor_interactivo.html`)

Se abre directamente en el navegador. Permite girar el modelo, animar las patas y cambiar las medidas para ver cómo cambian las proporciones. La pose es ilustrativa, no una simulación dinámica.

## Otras formas de ver las marchas

- `06_Aprendizaje_PPO/entrenamiento_real_20261016/ver_politica_mujoco.py`: ventana de MuJoCo (o video con `--video`).
- `06_Aprendizaje_PPO/entrenamiento_real_20261016/entrenar_en_vivo.py`: el entrenamiento en cámara lenta.
- `05_Locomocion/levantarse_acostarse_20261202/ver_postura.py`: levantarse y acostarse.
