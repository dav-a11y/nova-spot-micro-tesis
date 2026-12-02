# Levantarse y acostarse con PPO (MuJoCo), 2-dic-2026

Hay dos políticas PPO residuales, una para cada tarea. Son solo de simulación.

- **Levantarse**: parte acostado (cuerpo a ~3 cm del piso) y queda de pie (23,5 cm).
- **Acostarse**: hace lo contrario, sin golpear el cuerpo contra el piso ni ladearse.

## Resultados (100 episodios cada una; torque de 0,9 a 1,2 N·m, masa y fricción al azar)

| Política | Éxito | Caídas |
|---|---|---|
| Levantarse, final (3 M pasos) | 98 % | 2 % |
| Acostarse, final (3 M pasos) | 100 % | 0 % |
| Solo trayectoria base, levantarse | ≈ 19 % | |

Levantarse con el torque fijo: 97 % con 0,9 N·m y 100 % con 1,0 N·m (30 episodios en cada caso).

## Archivos

- `nova_sm3_postura.xml`: copia del modelo real con tres cambios. La pata se pliega más (fémur hasta
  1,75 rad, tibia hasta −2,75 rad), el torque de cada servo se limita a 1,1 N·m y las piezas del robot
  no chocan entre sí.
- `postura_env.py`: el entorno. Usa una trayectoria base (los pies suben o bajan bajo la cadera en
  2,5 s) más la corrección de la PPO en las 12 articulaciones. La tibia 1 se entrena como las demás;
  en el robot físico repetirá lo que haga la tibia 2.
- `entrenar_postura.py <modo>`: entrena la política y escribe `ppo_<modo>/epocas.csv`, con los
  premios y castigos por época.
- `graficas_postura.py`: genera las gráficas de `graficas/`: premios y castigos, recompensa y éxito,
  y pérdidas por época.
- `ver_postura.py`: muestra el entrenamiento en vivo (`--modo ambos`) o graba videos por tomas
  (`--video`, `--tomas`, `--quiero`).
- `evaluar_postura.py`: calcula el porcentaje de éxito de una copia de la política.
- `videos/`: cuatro videos de 3 tomas cada uno.
  - `levantarse_1_inicio.mp4`: copia de 50 000 pasos. Las tomas se eligieron con `--quiero
    caida,no,caida`; con esa copia se cae el 17 % de los episodios.
  - `acostarse_1_inicio.mp4`: política sin entrenar. Tres episodios seguidos; no se cae, pero queda
    ladeado o se desliza.
  - `levantarse_2_final.mp4` y `acostarse_2_final.mp4`: episodios seguidos con la política final.
- `descartado_v1/`: primer intento, con castigo cuadrático por la altura. Levantarse aprendió a
  volcarse a propósito para terminar antes el episodio; se corrigió con un premio positivo y un castigo
  por caída proporcional a los pasos que faltaban.

Se usa `../../.venv-mujoco/bin/python` (tiene mujoco, stable-baselines3, matplotlib y PIL).
