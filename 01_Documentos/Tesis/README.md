# Documento final de tesis

Esta carpeta reúne, desde el 1 de septiembre de 2026, el material que se
convertirá en la entrega final de la tesis sobre el robot cuadrúpedo Nova Spot
Micro. Es distinta del anteproyecto ubicado en `tesis_overleaf`: aquel archivo
sirve como antecedente y fuente revisable, pero no debe confundirse con el
documento final.

## Criterio de redacción

El texto final describirá el trabajo ejecutado y la evidencia obtenida. Se
emplearán formulaciones como:

- «se diseñó», «se implementó» y «se verificó» para actividades terminadas;
- «se analizó» y «se obtuvo» para resultados respaldados por datos;
- «se encontró» o «los resultados indicaron» para interpretaciones;
- «permaneció pendiente» o «no se demostró» cuando una actividad no esté
  cerrada.

No se transformarán automáticamente expresiones del anteproyecto como «se
realizará» en afirmaciones de cumplimiento. Cada afirmación en pasado deberá
estar respaldada por código, configuración, protocolo, registro, tabla, figura,
prueba o medición identificable.

## Cadena obligatoria de trazabilidad

Cada resultado del documento debe poder recorrerse en ambos sentidos:

`problema → pregunta → objetivo → actividad → método → evidencia → resultado → conclusión`

Una conclusión sin resultado verificable se tratará como una interpretación no
demostrada. Una simulación incluirá modelo, supuestos, parámetros, condiciones,
configuración, resultados, contraste e identificación explícita de sus
limitaciones.

## Organización inicial

- `Presentacion_PartiendoCronograma.pdf`: orientación de Proyecto de Grado II
  sobre ejecución, evidencia, criterios de aceptación y productos documentales.
- `MATRIZ_OBJETIVO_EVIDENCIA.md`: mapa vivo entre objetivos, métodos, evidencia,
  resultados y secciones finales.
- `PLAN_DOCUMENTO_FINAL.md`: estructura y reglas para migrar contenido del
  anteproyecto sin afirmar resultados todavía inexistentes.
- `../Documentacion/PROTOCOLO_CARACTERIZACION_FISICA.md`: procedimiento y
  criterios para obtener geometría, masas, mapa de canales y calibraciones sin
  confundir valores nominales con mediciones.

Los capítulos editables en LaTeX se incorporarán progresivamente cuando se
revise cada sección. Los datos pesados de rosbag2 permanecen en
`03_ROS2/rosbag2`; dentro de esta carpeta se citarán sus registros, hashes,
tablas y gráficas reproducibles sin duplicar las bases de datos.

## Primera versión compilable

La fuente principal es `Thesis.tex` y `compilar.sh` genera el único PDF de la tesis,
`Tesis_Nova_Spot_Micro.pdf`. Esta versión integra el contenido reutilizable
del anteproyecto con capítulos nuevos de metodología ejecutada, desarrollo,
resultados, discusión, conclusiones provisionales y trabajo pendiente.

El capítulo 7 documenta el modelo matemático efectivamente implementado:
cinemática directa e inversa, jacobiano, dinámica nominal, actuadores,
contacto y estabilidad. Sus verificaciones computacionales son reproducibles,
pero se distinguen expresamente de la validación física aún pendiente.

Para compilar desde esta carpeta:

```bash
latexmk -pdf -interaction=nonstopmode -halt-on-error -outdir=build Thesis.tex
```

El PDF es preliminar porque todavía faltan la caracterización y validación
física y una comparación experimental final emparejada. PPO fue entrenado y
evaluado, pero la política obtenida se rechazó porque ninguna escala positiva
cumplió el criterio conjunto; deberá rediseñarse antes de repetir la campaña.
La palabra «preliminar» no autoriza a completar apartados con resultados
esperados.

## Evidencia visual

El PDF incorpora gráficas procedentes de ensayos aceptados, resultados
negativos trazables y dos diagramas de arquitectura. La trazabilidad entre figura, datos,
conclusión y limitación se mantiene en `INDICE_EVIDENCIAS_VISUALES.md`.

Las figuras específicas de contacto y MuJoCo se regeneran desde los CSV con:

```bash
python3 generar_figuras_resultados.py
./compilar.sh
```

No se incorporarán capturas de una simulación como sustituto de datos. Las
capturas futuras podrán documentar montaje o contexto, mientras que las
afirmaciones cuantitativas deberán apoyarse en tablas y gráficas reproducibles.

## Regla permanente para cada avance

Después de cada avance técnico se aplicará este flujo:

1. identificar qué objetivo y requisito atiende;
2. ejecutar una verificación proporcional al cambio;
3. conservar configuración, versión, datos, pruebas y posibles fallos;
4. decidir explícitamente si el criterio de aceptación se cumplió;
5. actualizar `10_Historial/CONTINUIDAD.md`, el seguimiento y GitHub;
6. incorporar al documento de tesis únicamente los métodos y resultados
   respaldados, junto con sus gráficas, limitaciones y conclusión permitida;
7. recompilar y revisar visualmente el PDF cuando cambie su contenido.

Si un ensayo falla o el resultado es inconcluso, se documentará como tal para
la trazabilidad, pero no se presentará en la tesis como cumplimiento. Si aporta
una decisión técnica o una limitación relevante, podrá aparecer en metodología
o discusión con esa clasificación explícita.

## Fuente recibida

La presentación fue copiada desde
`/home/pavilion/Descargas/Presentacion_PartiendoCronograma.pdf`. Ambas copias
tenían el SHA-256:

`200ed2f5ada680325b5bbbd9efd83e2e906b9bdb65c609715d209c7a88cdc160`

## Objetivos vigentes al 7 de septiembre de 2026

Se adoptó literalmente el objetivo general y los cuatro específicos suministrados por el usuario. OE1: hardware/software; OE2: modelado; OE3: control aprendido; OE4: margen de estabilidad estática, seguimiento de posición articular y repetibilidad del patrón de marcha. Matriz y referencias internas sincronizadas. PDF recompilado de 72 páginas.

## Unificación con el anteproyecto (22 de octubre de 2026)

El contenido de `tesis_overleaf` que no estaba en este documento quedó
integrado: el alcance y los productos esperados del anteproyecto con su estado
(capítulo 5), el plan metodológico de ocho fases con su diagrama y su
correspondencia con la ejecución (capítulo 10), y el cronograma Gantt y el
presupuesto con su conciliación (capítulo 18). `tesis_overleaf` se conserva sin
cambios como antecedente; el documento de entrega es este.

## Reproducción, protocolos e integridad

Secciones que estaban en los anexos de la tesis hasta el 17-nov-2026 (se sacaron del documento para acortarlo).

### Protocolos aplicables

Los procedimientos no se transcriben de forma abreviada para evitar dos
versiones divergentes. Las fuentes versionadas son:


- `07_Robot_real/documentacion/PROTOCOLO_EXPERIMENTAL_BORRADOR.md`: ensayo, ciclo,
fallo, intervención, métricas y criterios provisionales;
- `02_Hardware/caracterizacion/PROTOCOLO_CARACTERIZACION_FISICA.md`: fotografías,
geometría, masas y mapa de canales;
- `07_Robot_real/documentacion/PROTOCOLOS_FISICOS/`: puesta en marcha, calibración,
identificación y progresión de la marcha;
- `03_ROS2/PROTOCOLO_NODO_PRUEBAS_SEGURIDAD.md`: estímulos
aislados del supervisor;
- `04_Simulacion/PROTOCOLO_PERTURBACIONES_GAZEBO.md`: condiciones para
fricción, empujes, ruido y retardos;
- `06_Aprendizaje_PPO/PROTOCOLO_PPO_RESIDUAL.md`: contrato y campaña de la
capa aprendida;
- `07_Robot_real/camaras/protocolo_repetibilidad.py`: ensayos físicos
con orden alternado, comprobación de salud y análisis tras cada caminata;
- `07_Robot_real/camaras/ciclo_mejora.py`: ciclo de prueba en el robot,
actualización del modelo del actuador y reentrenamiento;
- `07_Robot_real/camaras/calibrar_postura_colores.py`: ajuste de la
postura base del robot a la de la simulación con las cámaras.



### Comandos mínimos de reproducción

La construcción y las pruebas deterministas se ejecutan desde la raíz:

```bash
source /opt/ros/humble/setup.bash
colcon build --packages-select \
  nova_sm3_description nova_gait_controller
source install/setup.bash
python3 -m pytest -q 03_ROS2/nova_gait_controller/test
```

Los nueve escenarios dinámicos del supervisor se reproducen con:

```bash
ROS_DOMAIN_ID=93 \
03_ROS2/ejecutar_pruebas_dinamicas_supervisor.sh \
  /tmp/pruebas_dinamicas_supervisor
```

La línea base se lanza con `demo.launch.py`; antes de grabar se debe
comprobar instancia única mediante `ros2 node list | sort | uniq -c` y
confirmar los suscriptores del grabador en el tópico de órdenes. El análisis se
realiza con `04_Simulacion/analizar_gateo_rosbag.py` y
`04_Simulacion/analizar_contactos_rosbag.py`. La equivalencia se agrega con
`04_Simulacion/comparar_simuladores_equivalentes.py`; en MuJoCo se reinicia
primero la postura clave (keyframe) `stand`. Las rutas exactas de bolsa,
configuración y hashes se toman del registro de cada ensayo, nunca de una bolsa
con marca `ENSAYO_INVALIDO.md`.

### Comandos de la fase física

Entrenamiento de una semilla con el actuador real (ejemplo de gateo, desde
`06_Aprendizaje_PPO/entrenamiento_real_20261016`):

```bash
python -I entrenar_ppo_real.py --completo --aleatorizar \
  --marcha gateo --femur 15 --tibia 10 --apertura 8 \
  --timesteps 3000000 --lr 1e-4 --target-kl 0.03 --n-steps 2048 \
  --actuador actuadores_reales_v5.json --dt 0.03 \
  --w-avance 10 --w-actitud 30 --w-lateral 20 --w-giro 10 \
  --w-giro-ciclo 5 --w-suavidad 0.3 --w-coxas 1.0 \
  --seed 13 --output ppo_v14_gateo
```

Selección de la mejor copia de una campaña y prueba en el robot (desde
`07_Robot_real/camaras`):

```bash
python -I ../../06_Aprendizaje_PPO/entrenamiento_real_20261016/seleccionar_copias.py \
  --marcha gateo --carpeta ppo_v14_gateo --semillas 2
python3 protocolo_repetibilidad.py --sesion <nombre> --repeticiones 3 \
  --duracion-s 180 --pausa-s 120 \
  --condicion "gateo_base:gateo::--apertura 8" \
  --condicion "gateo_ppo:gateo:<política>/policy.zip"
python3 analizar_repetibilidad.py --sesion <nombre>
python3 ciclo_mejora.py --vueltas 2
```

Las figuras de la fase física se regeneran con
`01_Documentos/Tesis/generar_figuras_ppo_fisico.py`, y las tablas de inventario
de entrenamientos y ensayos con
`01_Documentos/Tesis/generar_inventario_resultados.py`. Los videos no se versionan
por su tamaño; los registros de sensores, diagnósticos, análisis de video y
catálogos (`grabaciones/catalogo.csv` y `grabaciones/ciclos.csv`) sí.

### Reglas de integridad y repetición

Cada resultado debe conservar fecha, versión, parámetros, marcadores de inicio
y fin, número de ciclos, criterio de exclusión y SHA-256. El ciclo 1 se mantiene
como transitorio; la unidad independiente es el ensayo. No se mezclan bolsas
creadas con cadencias, geometrías o perfiles diferentes. Las tentativas fallidas
se conservan con su causa y no entran en las estadísticas aceptadas.

El flujo de integración continua en
`.github/workflows/pruebas-automaticas.yml` compila los dos paquetes,
ejecuta las pruebas Python y repite los escenarios dinámicos en cada
`push` y `pull_request`. Esto detecta regresiones del software, pero no reemplaza las campañas dinámicas extensas ni la validación física.

### Lista de transición al prototipo

El orden F0--F4 se conserva en el plan de validación física fechado el 2 de
septiembre y versionado en el repositorio. La
secuencia prevista es: ensamble y caracterización sin energía; seguridad
eléctrica y OE; calibración canal por canal; integración suspendida y luego con
soporte; instrumentación y contraste del modelo. En la fase de octubre y noviembre se ejecutaron la calibración, la integración suspendida y la instrumentación, y las
políticas PPO se ejecutaron solo con el robot suspendido, aunque la seguridad eléctrica no se había completado; ese riesgo lo mitigaron los topes por
articulación, el límite de cambio por paso y la orden de apagado del firmware.
La integración con soporte y la marcha sobre el suelo requieren completar antes la seguridad eléctrica y la alimentación.

