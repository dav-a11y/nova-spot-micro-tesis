# Panel de control web del Nova Spot Micro

Página que corre en el PC y se abre en el navegador (también desde el celular en la misma red) para elegir
la marcha y hacer caminar al robot.

## Uso

```
.venv-mujoco/bin/python Panel/servidor_panel.py            # Uno en /dev/ttyACM0
.venv-mujoco/bin/python Panel/servidor_panel.py --serie /dev/ttyACM1
```

Abre <http://localhost:8080>. El programa imprime también la dirección para el celular. Arriba se ve si el
Arduino está conectado. **Destino** elige entre **Simulado** y **Robot real**; el robot real solo se puede
elegir con el Uno conectado.

## Etapa 2 (30 de noviembre de 2026): robot real

- **Caminar en el robot** lanza `ejecutar_politica_robot.py` con la marcha, el modo y la duración elegidos,
  los mismos argumentos del comando que muestra la página. La vigilancia de movimiento queda siempre activa
  (nunca se pasa `--sin-vigilancia`).
- **Gráficas en vivo:** salen del CSV que escribe el programa, línea a línea (`buffering=1`, único cambio
  en `ejecutar_politica_robot.py`). El «medido» sale de los sensores con `delta_modelo`, igual que la
  observación de la política. Las articulaciones sin sensor (tibia 1, ENC_T1; tibia 4, C11) aparecen como
  «sin sensor». Los ángulos se miden respecto a la postura de pie.
- **Registros:** van a `Experimentos/entrenamiento_real_20261016/registros_panel/`
  (`panel_<marcha>_<modo>_<s>s_<fecha>.csv`, `.config.json`, `.inicio.txt`).
- **Cómo termina una caminata.** En los tres casos el programa sale por su `finally`, que envía `X`, y el
  firmware (`terminarStreaming`) sostiene las coxas en equilibrio y suelta fémures y tibias.
  - Al cumplirse el tiempo, termina el ciclo en curso.
  - **PARAR** (o Esc) le manda Ctrl+C (SIGINT) al programa. Si no responde en 4 s, se cierra a la fuerza;
    el firmware también sostiene las coxas al pasar 300 ms sin órdenes.
  - Si la vigilancia ve que los servos no se mueven, detiene la caminata y la página muestra el motivo.
- **Prueba:** se probó con un Uno simulado en un pty que responde como el firmware: caminata PPO y
  nominal, PARAR (llega `X` en menos de 1 s), fin por tiempo y vigilancia con servos quietos. **Falta la
  prueba con el robot.** El lector del CSV se comparó con la caminata real
  `camaras/grabaciones/robot05_trote_v32_60s_1925` (fémures: r = 0,87 a 0,99 entre orden y sensor).

## Etapa 1 (30 de noviembre de 2026): modo simulado

- **Marchas:** gateo, paso, trote, carrera, galope y pace. Cada tarjeta muestra el diagrama de apoyos
  (cuándo está cada pata en el aire) a media velocidad, la duración del ciclo, la viabilidad en simulación y
  el parecido robot–simulación de la política elegida.
- **Modo nominal o PPO y duración de 5 a 60 s.**
- **Caminar** pide confirmar que el robot está suspendido. Solo se permite una caminata a la vez.
  **PARAR** (o la tecla Esc) la detiene.
- **Robot visto desde arriba:** las patas en el aire se iluminan. Sin caminata, muestra una vista previa
  de la marcha elegida.
- **Gráfica de ángulo ordenado contra medido** de cualquier fémur o tibia, con el error medio de los
  últimos 6 s.
- **Orden para el robot real:** el comando de `ejecutar_politica_robot.py` que haría esa misma caminata.

La simulación usa la trayectoria real de cada marcha (`entrenar_ppo_real.generar_marcha`) con los
parámetros del `metadata.json` de la política elegida
(`politicas_elegidas_20261105` y `politica_pace_20261106`). El «medido» es la orden retrasada 87 ms con
ruido; no viene de MuJoCo ni del robot. En modo PPO se muestra la marcha base, porque la red necesita los
sensores del robot.

## Próximas etapas

3. En vivo: cámara (`Experimentos/camaras/vista_vivo.py`) y gráficas con los sensores reales.
4. Extras: historial de caminatas y órdenes por voz.
