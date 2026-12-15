# Firmware y sistemas embebidos

El robot usa un **Arduino Uno** (ATmega328P) como interfaz de entrada y salida entre el PC, que ejecuta la
marcha y la política PPO, y el hardware. El Arduino no decide la marcha. Recibe los ángulos, aplica las
protecciones, mueve los servos y responde con las lecturas de los sensores.

```
 PC (Ubuntu, bucle de 30 ms) ──USB serie 115 200──► Arduino Uno ──I²C 400 kHz──► PCA9685 (0x40, 50 Hz) ──PWM──► 12 servos MG996R
                                                     │  ├──I²C──► TCA9548A 0x70 / 0x71 ──► encoders AS5600 (0x36)
                                                     │  └──I²C──► IMU BNO055 (0x28, opcional; el robot no la tiene montada)
                                                     └──A0 + D4–D7──► MUX analógico CD74HC4067 ──► potenciómetros
```

La Raspberry Pi 4 se probó como controlador a bordo y quedó como trabajo futuro. Su código está en
[`../Raspberry/`](../Raspberry/README.md) (ver la sección final).

## Contenido

| Carpeta | Qué es |
|---|---|
| [`movimiento_suspendido_11_servos/`](movimiento_suspendido_11_servos/movimiento_suspendido_11_servos.ino) | **Firmware de la tesis** (5-nov-2026). Es el usado en los ensayos con las políticas elegidas; su `.hex` está en `06_Aprendizaje_PPO/entrenamiento_real_20261016/politicas_elegidas_20261105/`. El nombre viene de su primera versión, de once servos; esta gobierna los doce. |
| [`firmware_local_20261119/`](firmware_local_20261119/CONTINUAR_DESDE_AQUI_20261119.md) | **Última versión cargada en el robot** (19-nov). Es la misma, más la tolerancia a encoders que bloquean el bus I²C y la compensación de holgura de las coxas 2 y 3. Incluye `herramientas_20261119/` (scripts de Python para probarla). |
| `sketches_uno_20261019/` | Las ~20 versiones y diagnósticos de octubre: bus I²C (`diagnostico_i2c`, `recuperar_i2c`, `monitor_bus_i2c`…), multiplexor (`lectura_mux_16ch`, `diagnostico_mux_pines`…), encoders (`mapa_as5600`, `prueba_as5600_directa`…), `respaldo_flash` y `sketch_vacio`. |
| `diagnostico_pca9685_uno/`, `prueba_servos_uno/`, `prueba_pca9685_ch6/`, `escaner_i2c_mega/` | Primeras pruebas del PCA9685 y del bus I²C (agosto–septiembre), con Uno y Mega. |
| `sketches_home_pi/` | Bocetos de las primeras pruebas por pata. |
| `AVANCES_PCA9685_2026-08-24.md` | Notas de la integración inicial PCA9685 + MG996R. |

Otra copia, la del bucle de entrenamiento real, está en
`06_Aprendizaje_PPO/entrenamiento_real_20261016/firmware_uno/`. Incluye `caminata_estable_20261016.ino`, la
caminata en lazo abierto del 16-oct.

## Conexiones del Arduino Uno

| Pin del Uno | Va a | Notas |
|---|---|---|
| A4 (SDA), A5 (SCL) | PCA9685, TCA9548A 0x70 y 0x71, BNO055 | Bus I²C a 400 kHz, con un tiempo límite de 3 ms |
| A0 | SIG del CD74HC4067 | Lectura de los potenciómetros (ADC 0–1023) |
| D4, D5, D6, D7 | S0, S1, S2, S3 del CD74HC4067 | D4 es el bit de menor peso |
| D8 (opcional) | RESET de los dos TCA9548A | Solo en la versión del 19-nov; hoy `PIN_RST_TCA = 255` (sin cablear) |
| USB | PC | 115 200 baudios. Abrir el puerto reinicia el Uno |

Los servos se alimentan con una fuente externa, con la masa común a la del Uno. El cableado completo está en
[`../Raspberry/MAPA_CONEXIONES_CONFIRMADO.md`](../Raspberry/MAPA_CONEXIONES_CONFIRMADO.md) y los esquemáticos
en `../Electronica/kicad_nova/`.

### Canales de los servos y topes (5-nov)

| Articulación | Canal PCA | Base (°) | Tope mín. | Tope máx. |
|---|---|---|---|---|
| Coxa 1 / 2 / 3 / 4 | 0 / 1 / 2 / 3 | 159 / 42 / 64 / 82 | 105 / 10 / 25 / 60 | 170 / 85 / 90 / 105 |
| Fémur 1 / 2 / 3 / 4 | 4 / 5 / 6 / 7 | 110 / 100 / 100 / 100 | 30 / 45 / 40 / 25 | 140 / 135 / 160 / 135 |
| Tibia 1 / 2 / 3 / 4 | 12 / 9 / 10 / 14 | 100 / 166 / 100 / 144 | 12 / 155 / 11 / 130 | 160 / 180 / 160 / 175 |

Los topes son las tablas `TOPE_MIN` y `TOPE_MAX` del firmware. Salen de los límites medidos en el robot con
10° de margen y se aplican a **cualquier** orden en `escribirServo()`. Un ángulo de 0–180° se convierte en un
pulso de 102–512 cuentas del PCA9685 (≈ 0,5–2,5 ms a 50 Hz).

## Protocolo serie

Al arrancar, el firmware apaga todas las salidas, escribe `LISTO…` y envía telemetría cada 100 ms:

```
DATA,ms,estado,orden_CH0..orden_CH11,ADC_CH0..ADC_CH15
```

Las órdenes son de **un carácter**:

| Orden | Modo |
|---|---|
| `@` | **Transmisión continua** (marchas y políticas PPO). Las coxas quedan en su equilibrio, con una corrección lenta. |
| `+` | Igual que `@`, pero las coxas también siguen la orden (galope y pace). |
| `$` | Igual que `@`, y cada respuesta agrega los 16 canales analógicos y los 16 encoders. |
| `^` | Escaneo del bus I²C y de los canales de los TCA9548A. |
| `b` | Gateo en lazo abierto ejecutado por el propio Arduino (primera marcha física). |
| `&` / `#` | Reposo con las 12 articulaciones en su base / solo las coxas sostenidas. |
| `!`*n*, `%` | Identificación del sensor de una articulación (*n* = `0`…`9`, `a`, `b`) / de todas. |
| `p`, `c`, `a`, `f`, `l`… | Postura base y pruebas de calibración por grupo de articulaciones (ver la cabecera del `.ino`). |
| `x` | **Apagar** las 16 salidas PWM de inmediato. |
| `?`, `~`, `*`*n* | Solo en la versión del 19-nov: ver o borrar la lista de encoders malos, y elegir la variante de compensación de las coxas (*n* = 0…5, se guarda en la EEPROM). |

En los modos `@`, `+` y `$`, el firmware lleva los servos a su base uno por uno, responde `STREAM_LISTO` y
luego atiende una línea por paso de control:

```
PC  → Uno:  S,a0,a1,…,a11          12 ángulos de servo: 0–3 coxas, 4–7 fémures, 8–11 tibias
Uno → PC:  R,ms,C5,C6,C9,C1,C3,C2,C10,C11,ENC_T2,C0,C8,ENC_T1,ENC_F1,ENC_F4,IMU_H,IMU_R,IMU_P,IMU_AX,IMU_AY,IMU_AZ,IMU_CAL
```

`Cn` son los potenciómetros del canal *n* del multiplexor (0–1023), y `ENC_*` el ángulo crudo de un AS5600
(0–4095 = 0–360°). Un `-1` indica un sensor que no responde o que no existe (la IMU no está montada). El orden
de los campos es la lista `SENSORES` de `06_Aprendizaje_PPO/entrenamiento_real_20261016/ejecutar_politica_robot.py`,
que es el programa del PC que habla con el firmware.

### Protecciones

- Cada orden se recorta a los topes de su canal y a ±45° de la base de la articulación.
- Cada articulación cambia **como mucho 3° por línea**, aunque el PC pida un salto mayor.
- Si pasan **300 ms sin líneas** (programa cerrado, cable suelto) o llega `x`, termina el modo y responde
  `FIN_STREAM timeout` o `FIN_STREAM orden`. Fémures y tibias se apagan, y las coxas quedan sostenidas, porque la
  coxa 2 cae por su peso si se suelta.
- El bus I²C tiene un tiempo límite de 3 ms (`Wire.setWireTimeout`): si se bloquea, se reinicia y la lectura
  sale como `-1`, sin colgar el firmware.
- En el modo de transmisión se toman 4 muestras por potenciómetro (8 en reposo), para que leer todos los
  sensores quepa en el periodo de 30 ms.
- El PC, al cerrarse, envía `x`.

### Cambios del 19-nov (`firmware_local_20261119/`)

- **Encoders que bloquean el bus.** Un AS5600 dañado detrás de un TCA9548A dejaba SDA/SCL en bajo y bloqueaba también
  el PCA9685. Ahora, después de cada lectura, el firmware comprueba el bus. Si quedó bloqueado, lo libera con 9 pulsos
  en SCL y un STOP, reconfigura el PCA9685 y reenvía las órdenes. Además marca ese encoder como malo en la EEPROM y ya
  no lo vuelve a leer.
- **Compensación de holgura** de las coxas 2 y 3 en el modo `+` (orden `*`*n*); quedó activa la variante 4.
- RAM: hay que dejar **≥ 440 bytes libres**. Con 366–386 bytes, las líneas `R,` salían corruptas.

## Compilar y cargar

Se necesita [`arduino-cli`](https://arduino.github.io/arduino-cli/) con el núcleo `arduino:avr`:

```bash
arduino-cli core install arduino:avr
cd 02_Hardware/Firmware_y_sistemas_embebidos/movimiento_suspendido_11_servos   # o firmware_local_20261119/movimiento_suspendido_11_servos
arduino-cli compile --fqbn arduino:avr:uno --output-dir build .
arduino-cli upload  --fqbn arduino:avr:uno -p /dev/ttyACM0 .
```

Comprobado el 15-dic-2026 con arduino-cli 1.6.0 y arduino:avr 1.8.8:

| Versión | Flash | RAM global (libre) |
|---|---|---|
| 5-nov | 28 048 B (86 %) | 1 594 B (454 B libres) |
| 19-nov | 29 808 B (92 %) | 1 602 B (446 B libres) |

Para cargar el `.hex` exacto de la tesis, sin compilar:

```bash
avrdude -p atmega328p -c arduino -P /dev/ttyACM0 -b 115200 -D \
  -U flash:w:06_Aprendizaje_PPO/entrenamiento_real_20261016/politicas_elegidas_20261105/firmware_movimiento_suspendido_11_servos_20261105.hex:i
```

Prueba rápida, sin mover nada: abre el monitor serie a 115 200 baudios
(`arduino-cli monitor -p /dev/ttyACM0 -c baudrate=115200`). Deben aparecer `LISTO` y las líneas `DATA,…`, y con
`^` se ve el escaneo del bus. La versión del 19-nov trae además `herramientas_20261119/diag2.py` y
`stream_test.py` (200 pasos de transmisión, sin líneas corruptas).

## Raspberry Pi 4 (controlador a bordo, trabajo futuro)

Antes del Arduino se probó gobernar el PCA9685 directamente desde una Raspberry Pi 4 con Ubuntu 22.04 y ROS 2.
Todo está en [`../Raspberry/`](../Raspberry/README.md):

- `codigo/pca9685_seguro.py`: controlador PWM con la línea `OE` y apagado global.
- `codigo/leer_as5600_tca.py`: lectura de los encoders a través de los TCA9548A.
- `codigo/interfaz_pwm_ros2.py` y `codigo/control_marchas_ros2.py`: trayectorias ROS 2 → PWM.
- `codigo/*_thonny.py`: pruebas por articulación desde Thonny.
- `preparacion/`: scripts para instalar ROS 2 en la Pi.
- `DIAGRAMA_CABLEADO_PI4_PCA9685_LM2596.pdf` y `MAPA_CONEXIONES_CONFIRMADO.md`: cableado.

En los ensayos de la tesis se usó el esquema PC + Arduino Uno. Llevar el bucle de control a la Pi para que el robot
sea autónomo queda como trabajo futuro (capítulo 16 de la tesis).
