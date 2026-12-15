# 02 · Hardware del robot físico

El robot tiene 12 servos MG996R (coxa, fémur y tibia por pata), un controlador PWM PCA9685, encoders AS5600 en
dos multiplexores I²C TCA9548A y potenciómetros leídos con un multiplexor analógico CD74HC4067. Un Arduino Uno
hace de interfaz de entrada y salida, con protecciones, y el PC ejecuta la política PPO.

| Carpeta | Contenido |
|---|---|
| [`Firmware_y_sistemas_embebidos/`](Firmware_y_sistemas_embebidos/README.md) | **Firmware y sistemas embebidos:** conexiones del Uno, protocolo serie, protecciones, versiones y cómo compilar y cargar. El de la tesis es `movimiento_suspendido_11_servos/`; `firmware_local_20261119/` es la variante tolerante a encoders que bloquean el bus I²C (19-nov). Incluye cómo compilarlo y cargarlo. |
| `Electronica/kicad_nova/` | Esquemáticos en KiCad. |
| `caracterizacion/` | Medidas y masas del robot (`medidas_robot_fisico.svg`, CSV), características del servo y protocolos de caracterización. |
| [`Raspberry/`](Raspberry/README.md) | Raspberry Pi 4, propuesta como controlador a bordo (trabajo futuro): conexiones, pruebas de hardware y `preparacion/` (scripts para instalar ROS 2 en la Pi). |

## Cargar el firmware

```bash
cd 02_Hardware/Firmware_y_sistemas_embebidos/movimiento_suspendido_11_servos
arduino-cli compile --fqbn arduino:avr:uno --output-dir build .
avrdude -p atmega328p -c arduino -P /dev/ttyACM0 -b 115200 -D -U flash:w:build/movimiento_suspendido_11_servos.ino.hex:i
```

El `.hex` exacto del 5-nov está en `06_Aprendizaje_PPO/entrenamiento_real_20261016/politicas_elegidas_20261105/`.
