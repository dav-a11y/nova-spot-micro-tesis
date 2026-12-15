# 05 · Modos de locomoción

## Las marchas

| Marcha | Cómo se mueve | Política elegida (en `06_Aprendizaje_PPO/entrenamiento_real_20261016/ppo_v10_robot/`) |
|---|---|---|
| Gateo | Una pata a la vez, con pausas: delantera izquierda, trasera derecha, delantera derecha, trasera izquierda. | `ppo_v27_gateo_semilla_7013_4100k` (tesis); `ppo_v32_gateo_semilla_9009_4600k` (robot, 30-nov) |
| Paso | Una pata a la vez, en el mismo orden que el gateo, pero sin pausas. | `ppo_v24_paso_semilla_4109_200k` (tesis); `ppo_v32_paso_semilla_9109_300k` (robot, 30-nov) |
| Trote | Las patas diagonales se mueven juntas: dos en el aire y dos apoyadas. | `ppo_v32_trote_semilla_9209_650k` |
| Carrera | Trote rápido con un instante en que las cuatro patas van en el aire. | `ppo_v32_carrera_semilla_9301_500k` |
| Galope | Primero las traseras y luego las delanteras, casi juntas; las coxas abren al levantar la pata. | `ppo_v32_galope_semilla_9407_475k` |
| Pace | Las dos patas de un mismo lado a la vez; las coxas llevan el cuerpo hacia el lado apoyado. | `ppo_v34_pace_semilla_9517_1600k` |
| Levantarse / acostarse | Pasa de acostado (3 cm) a de pie (23,5 cm) y al revés. Solo simulación. | [`levantarse_acostarse_20261202/`](levantarse_acostarse_20261202/README.md) |

Cada marcha es una **marcha base** (trayectoria fija de los pies) más una **corrección PPO** de ±4,6° por
articulación. La marcha base la genera `generar_marcha()` en
`06_Aprendizaje_PPO/entrenamiento_real_20261016/entrenar_ppo_real.py`, con los parámetros que guarda el
`metadata.json` de cada política. En ROS 2, el gateo y el paso nominales están en
`03_ROS2/nova_gait_controller/config/gaits.yaml`.

Para ver cualquier marcha: el panel web ([`08_Interfaz_grafica/`](../08_Interfaz_grafica/README.md)) o
`ver_marcha_sim.py` y `ver_politica_mujoco.py` en `06_Aprendizaje_PPO/entrenamiento_real_20261016/`.

## Diseño y ajuste de la marcha base (agosto–septiembre)

| Archivo o carpeta | Contenido |
|---|---|
| `documentacion/` | Diseño y validación de la marcha paso, fases y contactos previstos, galope experimental. |
| `curvas_descenso_cartesianas_20260824/`, `exploracion_curvas_descenso_gazebo_20260827/` | Forma del descenso del pie (`evaluar_curvas_descenso.py`). |
| `liberacion_trasera_cartesiana_*`, `resultados_liberacion_*`, `resultados_preload_*` | Liberación de las patas traseras y precarga (`evaluar_liberacion_trasera.py`, `comparar_contactos_liberacion_20260901.py`). |
| `resultados_gateo_*`, `resultados_paso_*`, `comparacion_paso_20260814/` | Gateo y paso con distintas alturas y repeticiones en Gazebo. |
| `velocidades_nominales_20260901/` | Velocidad de cada marcha nominal (`evaluar_velocidades_nominales.py`). |
| `generar_graficas_cinematica.py` | Gráficas de cinemática para la tesis. |
| `CIERRE_RUTA_5_PUNTOS_20260901.md` | Cierre de la ruta de ajuste de septiembre. |
