# Continuar desde aquí — 19 de noviembre de 2026 (16:20)

Punto de retorno del trabajo con el robot físico (pace v34 y demás marchas con cámaras).
Nada de esto está en el repositorio: el usuario pidió trabajarlo en local y decidir después si se sube.

## Dónde quedó cada cosa

| Qué | Dónde |
|---|---|
| Firmware modificado (cargado en el Arduino Uno) | `~/CODIGO/movimiento_suspendido_11_servos/movimiento_suspendido_11_servos.ino` (sha1 `aeb9b2a0…`) |
| Copia de respaldo del mismo firmware | `~/CODIGO/movimiento_suspendido_11_servos_20261119_final.ino` |
| Firmware original (sin cambios) | repo: `02_Hardware/Firmware_y_sistemas_embebidos/movimiento_suspendido_11_servos/` (sha1 `fa961fe2…`) |
| Herramientas de diagnóstico | `~/CODIGO/herramientas_20261119/` (ver abajo) |
| Videos y registros de hoy | repo: `07_Robot_real/camaras/grabaciones/*20261119*` (sin commit) |
| Scripts de cámaras cambiados | repo: `07_Robot_real/camaras/ver_4_camaras.sh` (modo `SIN_USB2=1`) y `ver_usb2.sh` (nuevo), sin commit |
| arduino-cli | `~/.local/bin/arduino-cli` 1.6.0 + núcleo `arduino:avr` 1.8.8 |

Cargar el firmware: `cd ~/CODIGO/movimiento_suspendido_11_servos && ~/.local/bin/arduino-cli compile -b arduino:avr:uno . && ~/.local/bin/arduino-cli upload -b arduino:avr:uno -p /dev/ttyACM0 .`
Volver al original: lo mismo desde `02_Hardware/Firmware_y_sistemas_embebidos/movimiento_suspendido_11_servos/` del repo.

## Qué se resolvió hoy

1. **El robot no se movía**: el encoder del **fémur 4 (TCA 0x71/5)** colgaba todo el bus I2C (también el PCA9685
   de los servos). Está **desconectado**. El del fémur 2 (0x70/4) también quedó desconectado. Tierra reforzada.
2. **Firmware tolerante a encoders colgados** (local): si un encoder cuelga el bus, lo libera (9 pulsos SCL + STOP),
   reconfigura el PCA, reenvía las órdenes y marca el encoder como malo en EEPROM (no lo vuelve a leer).
   - `?` muestra los malos, `~` borra la lista, `^` escaneo (marca `ENC_MALO_OMITIDO` / `COLGO_EL_BUS`).
   - Hoy quedó marcado **0x71/6** (colgó el bus una vez en un escaneo y el firmware lo recuperó solo).
   - Límite: el fémur 4 deja el bus sin ACK con las líneas en alto; eso solo se arregla con reset de los TCA.
     Opción D8 preparada (`PIN_RST_TCA`, hoy 255 = sin cablear). Para usarla: soltar RST de los TCA de 5 V,
     unir ambos RST a D8 (las placas probablemente traen pull-up; si no, 10 kΩ RST–VIN). El usuario decidió no hacerlo por ahora.
   - Cuidado con la RAM del Uno: dejar ≥ 440 B libres; con 366–386 B las líneas `R,` salían corruptas.
3. **Las 5 marchas corrieron** con el firmware nuevo (10 s cada una). Políticas del documento final (robot):
   gateo v32 9009, paso v32 9109, trote v32 9209, galope v32 9407, pace v34 9517.
   Comando: `SIN_USB2=1 07_Robot_real/camaras/caminata_con_camaras.sh <nombre> --politica ppo_v10_robot/<política>/policy.zip --duracion-s 10`

## PENDIENTE: patas 2 y 3 caídas hacia adentro en el pace (y galope)

- Solo pasa con el balanceo de coxas (modo `+`). Con `--coxa 0` las patas quedan rectas, pero el usuario quiere
  el balanceo tal cual la simulación.
- Medido: las coxas 1 y 4 siguen su orden (r ≈ 0,66–0,73); **las coxas 2 y 3 no (r ≈ 0,05–0,18)**, ni más lento
  (ciclo 0,9 s y 1,35 s). Con ±8° la coxa 2 casi no se mueve; con ±20° sí → **holgura mecánica ~±8°**.
- Coxa 3 tiene tope físico cerca de 70° (choca con la pata 1).
- Signo de la coxa 2: CORRECTO (+ángulo abre). El servo CH1 mueve la pata que se ve a la IZQUIERDA en la cámara HP.
- Compensación en firmware (orden `*` + dígito, guardada en EEPROM): 0 original, 1 doble amplitud, 2 +8° apertura,
  3 ambas, 4 coxa 2 +12° y coxa 3 +8°, 5 coxa 2 +15° y coxa 3 +8°. **Quedó activa la variante 4** (la mejor:
  coxa 3 bien; coxa 2 sigue cayendo).
- **Próximo paso (hardware, el usuario)**: revisar en las coxas 2 y 3 el tornillo del brazo del servo, las estrías
  del brazo y el juego de los engranajes (comparar con la coxa 1 o 4). Después: poner la variante 0, lanzar el pace
  con cámaras y medir la correlación orden–potenciómetro (meta ≥ 0,6 como las coxas 1 y 4).

## Otros datos útiles

- Encoders sin imán detectado: 0x70/3 (tibia 2, ENC_T2) y 0x71/1 → sus lecturas no sirven.
- La cámara USB2.0 se desconecta sola (falso contacto): usar `SIN_USB2=1` y `ver_usb2.sh` (ventana aparte con reconexión).
- En el shell del agente no usar `pkill -f` con patrones que aparezcan en el propio comando (se mata a sí mismo);
  y no encadenar `caminata_con_camaras.sh | grep` (el comando no termina): redirigir a un archivo.

## Herramientas (`~/CODIGO/herramientas_20261119/`, usar con `.venv/bin/python`)

- `diag2.py '^' '?'` — reinicia el Uno, muestra encoders malos y ejecuta órdenes (escaneo, etc.).
- `stream_test.py` — 200 pasos del modo caminata en postura fija; verifica que no haya líneas corruptas.
- `signo_coxa.py <índice> <canal MUX>` — mueve una coxa ±10° y da su pendiente en cuentas por grado.
- `amplio2.py 6 1` — coxa 2 ±20° y recorrido de su potenciómetro.
- `mov.py <carpeta>` — movimiento por cámara y por segundo en un video de caminata.
- `pata_video.py` — distancia cara–tibias en la cámara frontal (poco fiable: la cámara se mueve).

## Duda abierta: ¿4 o 6 marchas en el documento final?

El usuario cree que en el documento final quedaron solo 4 marchas (gateo, paso, trote y galope) y que el pace es extraoficial.
Los PDF de este PC (`~/Downloads/Tesis_Nova_Spot_Micro-2.pdf` del 17-nov 19:05, 96 págs., y `Thesis.pdf` del 12-nov) dicen
SEIS marchas (gateo, paso, trote, carrera, galope y pace) en el resumen y las conclusiones; "cuatro marchas" solo aparece en la
Figura 1 (Muybridge, perro real). Pendiente: que el usuario pase la versión más nueva si existe y confirme cuáles son las oficiales.
