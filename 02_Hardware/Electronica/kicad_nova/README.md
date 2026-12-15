# Esquemáticos eléctricos del Nova Spot Micro (KiCad 8)

Planos de la plataforma ensayada (PC + Arduino Uno), generados el 17-nov-2026.

| Hoja | Archivo | Contenido |
|---|---|---|
| 1 | `nova.kicad_sch` | Arduino Uno, controlador PWM PCA9685 (0x40), 12 servos MG996R, fuente de 6 V |
| 2 | `encoders.kicad_sch` | 2 multiplexores I²C TCA9548A (0x70 y 0x71) y 12 encoders AS5600 |
| 3 | `potenciometros.kicad_sch` | Multiplexor CD74HC4067, 12 seguidores de tensión (3 × LM324), 12 potenciómetros de 10 kΩ |

- `Esquematicos_Nova_Spot_Micro.pdf`: las tres hojas en PDF vectorial (A4, con rótulo).
- `svg/` y `png/` (300 ppp): una imagen por hoja.
- `lista_materiales.csv`, `nova.net` y `erc.rpt` (revisión eléctrica: 0 errores).
- `Nova.kicad_sym`: símbolos de los módulos (PCA9685, TCA9548A, AS5600, CD74HC4067) con sus pines de cabecera.

Para abrirlos: `kicad nova.kicad_pro`. Para regenerarlos: `./exportar.sh`
(ejecuta `generar_esquematicos.py`, que contiene el mapa de canales).

## Fuente del cableado

- Pines del Arduino: firmware `movimiento_suspendido_11_servos` (5-nov-2026). D4–D7 = S0–S3 del
  CD74HC4067 (D4 = bit de menor peso), A0 = SIG, A4/A5 = I²C a 400 kHz.
- Canales del PCA9685: Tabla de canales del capítulo 11 de la tesis (tibias en CH12, CH9, CH10 y CH14).
- Canales de los TCA9548A: mapa del operador y lecturas del firmware (0x70/1 fémur 1, 0x70/3 tibia 2,
  0x70/4 fémur 2, 0x71/5 fémur 4).
- Canales del CD74HC4067: `sensores_robot.json` y firmware. C4 y C7 sin articulación asignada en los registros.
