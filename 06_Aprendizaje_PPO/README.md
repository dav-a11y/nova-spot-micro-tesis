# 06 · Algoritmo de aprendizaje (PPO residual)

La red no controla todo el robot: **corrige** una marcha base. En cada paso de control lee 22 números
(8 ángulos medidos, la fase de la marcha y la corrección anterior) y devuelve 12 correcciones de ±4,6°.

- **Actor** (22 → 64 → 64 → 12, tanh): decide la corrección.
- **Crítico** (22 → 64 → 64 → 1): estima cuánta recompensa espera. Solo se usa para entrenar.
- Se entrena **solo en simulación** (MuJoCo), con el modelo del servo medido en el robot (retardo,
  zona muerta de 0,42°, ganancia) y masa, fricción y torque al azar en cada episodio (*sim-to-real*).
- Al robot pasa solo el actor, sin ruido y sin seguir aprendiendo.

## Carpeta principal: [`entrenamiento_real_20261016/`](entrenamiento_real_20261016/README.md)

| Archivo o carpeta | Contenido |
|---|---|
| `entrenar_ppo_real.py` | **Entorno y entrenamiento** (`NovaRealEnv`, recompensa, marcha base, modelo del servo). |
| `entrenar_en_vivo.py` | El mismo entrenamiento en cámara lenta, con entradas, actor, crítico y recompensa en pantalla. |
| `evaluar_viabilidad.py` | Viabilidad de una política en simulación. |
| `ver_politica_mujoco.py`, `ver_marcha_sim.py`, `ver_marcha_con_metadata.py` | Ver una política o la marcha base en MuJoCo. |
| `ejecutar_politica_robot.py` | Ejecuta la política en el robot real (ver `07_Robot_real/`). |
| `comparar_sim_real.py` | Parecido robot–simulación de una caminata grabada. |
| [`COMO_FUNCIONA_LA_RED.md`](entrenamiento_real_20261016/COMO_FUNCIONA_LA_RED.md) | Explicación de la red. |
| `ppo_v10_robot/` | **Políticas elegidas** y otras candidatas (`policy.zip` + `metadata.json`). |
| [`politicas_elegidas_20261105/`](entrenamiento_real_20261016/politicas_elegidas_20261105/README.md), [`politica_pace_20261106/`](entrenamiento_real_20261016/politica_pace_20261106/README.md) | Elección, sumas SHA-256, `verificar.sh` y entorno exacto (`requirements.txt`). |
| `ppo_v2` … `ppo_v34_*` | Cada campaña: configuración, registros y política final de cada semilla. |
| `graficas/` | Convergencia, recompensa y pérdidas. |
| [`ablacion_arquitecturas_20261217/`](entrenamiento_real_20261016/ablacion_arquitecturas_20261217/README.md) | **Ablación de arquitecturas** (17-dic): 5 redes × 3 marchas × 3 semillas (45 entrenamientos), con el porqué medido dentro de las redes. La más robusta, 128 ReLU → 64 tanh (`--arquitectura a4`): 81,8 % de media. Las mejores por marcha: trote, base/a4/a5 (~85 %); galope, a5 (80 %); carrera, a1 (97,8 %). Un crítico todo ReLU (a3) no aprende con recompensas grandes. |
| `actuadores_*.json`, `identificacion_*`, `sensores_robot.json` | Modelo del servo y calibración de sensores medidos en el robot. |
| `log_*.txt`, `seleccion_*`, `viabilidad_*` | Registros de entrenamiento, selección de copias y viabilidad. |

## Fase de simulación nominal (septiembre)

PPO residual con el modelo nominal en Gazebo y MuJoCo: `entrenar_ppo_mujoco.py`, `entrenar_ppo_gazebo.py`,
`entrenar_ppo_residual.py`, `campana_ppo_completa.py` y las carpetas `campana_*`, `reentrenamiento_*`,
`entrenamiento_ppo_*` y `ppo_residual_*`, con su protocolo en [`PROTOCOLO_PPO_RESIDUAL.md`](PROTOCOLO_PPO_RESIDUAL.md)
y decisiones en `documentacion/`.
