# Panel de control web del Nova Spot Micro

Página que corre en el PC y se abre en el navegador (también desde el celular en la misma red) para elegir
la marcha y hacer caminar al robot.

## Uso

```
.venv-mujoco/bin/python 08_Interfaz_grafica/panel_web/servidor_panel.py            # Uno en /dev/ttyACM0
.venv-mujoco/bin/python 08_Interfaz_grafica/panel_web/servidor_panel.py --serie /dev/ttyACM1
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
- **Registros:** van a `06_Aprendizaje_PPO/entrenamiento_real_20261016/registros_panel/`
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

## Etapa 3 (30 de noviembre de 2026): sensores, cámaras y código

La página tiene cuatro pestañas: **Caminar**, **Sensores**, **Cámaras** y **Código**.

- **Sensores.** Muestra la cadena de comunicación (PC → USB 115200 → Arduino Uno → PCA9685 y servos;
  potenciómetros por el multiplexor 4067; encoders AS5600 por el TCA9548A; IMU BNO055) y el protocolo
  (`@`/`+`, `S`, `R`, `X`, 300 ms). Muestra en vivo la última línea `S` enviada y la `R` recibida, campo por
  campo, y una tabla con cada sensor: lectura cruda, ángulo medido, ángulo ordenado y estado.
  - **Sensores que faltan.** Un sensor se da por malo si no responde, si `sensores_robot.json` lo marca
    `sin_sensor` o si en los últimos 3 s no sigue a su orden retrasada 87 ms (r < 0,5). Se estima «como si
    funcionara»: la orden retrasada por la ganancia media de las articulaciones del mismo tipo que sí
    funcionan. También se estima la lectura cruda que daría. Lo estimado se ve en violeta y con ≈, en la
    tabla y en la gráfica. La IMU no se estima.
  - Con la caminata real `robot05_trote_v32_60s_1925`, el panel detectó solo que la tibia 4 (C10) no
    sigue (r = −0,17), además de la tibia 1 (ENC_T1) y la tibia 3 (C11) ya marcadas.
- **Cámaras**, de dos formas:
  - **Imágenes de la grabación:** las que deja `grabar_caminata.py` en `07_Robot_real/camaras/vivo/`. No
    abren ninguna cámara.
  - **Directa:** una cámara USB de este PC con `ffmpeg` (MJPEG, 640 px, 10 imágenes por segundo). Se niega
    si `grabar_caminata.py` está grabando.
  - Cualquiera de las dos se puede fijar en la pestaña Caminar.
- **Encuadrar las 5 cámaras** (pestaña Cámaras). Son las de `vista_vivo.py`: HP de este PC, Logitech
  C170 y General Webcam (USB), HP del portátil 2 (SSH `pc2-camara`) y HP del PC Windows (SSH `pc-windows`).
  - Cada una se abre con el mismo dispositivo y formato con que la graba `grabar_caminata.py`, así que se
    ve exactamente el campo del video.
  - Muestra cruz central y tercios.
  - **Guardar referencia** guarda la imagen en `07_Robot_real/camaras/encuadre/<cámara>.jpg` (la fecha va en
    `referencias.json`). En otra sesión, **Referencia encima** la superpone con transparencia para dejar la
    cámara igual.
  - Si una cámara no abre, se muestra el motivo, por ejemplo que el PC remoto no responde.
  - Al salir de la pestaña se cierran todas las cámaras. En Windows se detiene su ffmpeg con la orden
    `parar` de `camaras_extra.json`.
  - Probado con las 3 USB. Las 2 remotas no respondían por SSH ese día: falta verlas en vivo.
- **Código.** Lista las secciones del código: la marcha elegida, el camino del PC al Arduino
  (`ejecutar_politica_robot.py`), el firmware y el propio panel. Cada una se muestra con su explicación y
  su código resaltado, y desde el PC se puede abrir en VS Code en esa línea.
  - Las secciones son comentarios `# ══ SECCIÓN <id> · <título> ══` en `entrenar_ppo_real.py`,
    `ejecutar_politica_robot.py` y `08_Interfaz_grafica/panel_web/*.py`. En esos dos archivos solo se añadieron comentarios
    (árbol sintáctico idéntico).
  - Del firmware se extraen funciones completas por su nombre, sin tocar el `.ino`.

### Código comentado para la sustentación

La pestaña **Código** sigue el orden en que se explica una caminata:
1. la marcha;
2. el entrenamiento PPO: entorno, observación, recompensa término por término, paso de simulación,
   aleatorización, evaluación y entrenamiento;
3. del PC al Arduino;
4. el firmware;
5. el panel.

Lo que se comentó:
- **`entrenar_ppo_real.py` y `ejecutar_politica_robot.py`:** solo se añadieron comentarios (árbol
  sintáctico idéntico al de antes).
- **Firmware del repositorio (`02_Hardware/Firmware_y_sistemas_embebidos/movimiento_suspendido_11_servos/`):** comentarios en las funciones
  que muestra el panel. Al quitar los comentarios el código es idéntico, así que el programa compilado no
  cambia. La copia de `~/CODIGO`, fuera del repositorio, no se tocó.
- **Panel:** cada función de Python y de JavaScript tiene su explicación.

Archivos del panel: `servidor_panel.py` (rutas web), `comun.py` (marchas y orden para el robot),
`caminata.py` (simulada y en el robot), `sensores.py` (sensores y estimación), `camaras.py`, `codigo.py` y
`static/index.html`.

## Próximas etapas

- Primera prueba en el robot suspendido (paso o gateo nominal, 10 s).
- Grabar con las cámaras desde el panel (lanzar `grabar_caminata.py` en vez del ejecutor).
- Leer los sensores sin caminar. Hoy el Uno solo los envía en modo streaming, que primero lleva los
  servos a la base.
- Historial de caminatas y órdenes por voz.
