# 07 · Pruebas en el robot real

El robot se probó **suspendido** de una barra: las patas se mueven en el aire y se compara su movimiento con la
simulación. Cada caminata se grabó con 4 o 5 cámaras sincronizadas y los sensores de las articulaciones.

| Carpeta | Contenido |
|---|---|
| [`camaras/`](camaras/README.md) | Grabación sincronizada (`grabar_caminata.py`, `caminata_con_camaras.sh`), análisis de video por colores, repetibilidad y vigilancia de movimiento. |
| `camaras/grabaciones/` | **Datos de cada caminata** (CSV de órdenes y sensores, configuración, análisis). Los videos no están (ver el README principal). |
| `camaras/diagnostico/` | Pruebas por articulación (coxas, fémures, tibias) y lectura de sensores. |
| `camaras/informes/` | Informes de las sesiones. |
| `documentacion/` | Protocolos de las pruebas físicas. |

## Hacer caminar el robot

1. Cargar el firmware (`02_Hardware/`) y conectar el Arduino Uno.
2. Desde el panel web en modo **Robot real** (`08_Interfaz_grafica/`) o con:

```bash
cd 06_Aprendizaje_PPO/entrenamiento_real_20261016
../../.venv-mujoco/bin/python ejecutar_politica_robot.py --politica ppo_v10_robot/<política>/policy.zip --duracion-s 60
```

Con cámaras: `07_Robot_real/camaras/grabar_caminata.py --nombre <nombre> -- <mismos argumentos>`.
El programa vigila que los servos se muevan y, al terminar, el firmware sostiene las coxas y suelta el resto.
