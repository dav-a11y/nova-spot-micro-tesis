# Panel de control web del Nova Spot Micro

Página que corre en el PC y se abre en el navegador (también desde el celular en la misma red) para elegir
la marcha y hacer caminar al robot.

## Uso

```
.venv-mujoco/bin/python Panel/servidor_panel.py
```

Abre <http://localhost:8080>. El programa imprime también la dirección para el celular.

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

2. Robot real: lanzar `ejecutar_politica_robot.py` con el comando que ya muestra la página. PARAR debe
   dejar las coxas sostenidas (`sostener_coxas.py`) y la vigilancia de movimiento debe seguir activa.
3. En vivo: cámara (`Experimentos/camaras/vista_vivo.py`) y gráficas con los sensores reales.
4. Extras: historial de caminatas y órdenes por voz.
