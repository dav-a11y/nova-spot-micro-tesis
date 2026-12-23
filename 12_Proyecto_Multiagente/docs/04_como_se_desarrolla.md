# Cómo se desarrolla el proyecto

Es la forma de trabajo que se sigue en cada fase del cronograma (`03_cronograma_entregables.md`).

## 1. Herramientas: solo lo ya instalado

| Para qué | Herramienta | Dónde |
|---|---|---|
| Simular y entrenar | **MuJoCo 3.9** en la CPU (12 hilos) | `.venv-mujoco` |
| Redes y MAPPO | **PyTorch** (MAPPO programado dentro del proyecto) | `.venv-mujoco` |
| Entornos | **Gymnasium** | `.venv-mujoco` |
| Comparar con un PPO estándar | **Stable-Baselines3** | `.venv-mujoco` |
| Mostrar el robot con ROS 2 (al final) | **Gazebo Harmonic + ROS 2 Humble** | sistema |

No se descarga nada nuevo. La fase 0 midió que con 12 procesos la simulación da unos 15 700 pasos de control por
segundo (`fase0_resultados.md`).

## 2. Ciclo de trabajo de cada fase

```
 1. Diseñar   → escribir en docs/ qué se va a hacer: entradas, salidas, recompensa y criterio de "listo"
 2. Programar → código en codigo/<fase>/, con pruebas automáticas en codigo/pruebas/
 3. Probar    → primero una corrida corta (minutos) para detectar errores
 4. Entrenar  → corrida larga en segundo plano, con 3 semillas, sin suspender el PC y con registro
 5. Evaluar   → en terrenos y mapas nunca vistos; métricas, gráficas y video
 6. Registrar → resultados en docs/, con fecha; entrada en 10_Historial/CONTINUIDAD.md
 7. Subir     → rama propia de la fase → Pull Request hacia main → fusionar cuando pasen las pruebas
```

## 3. Orden de construcción del código

```
codigo/
├── comandos/      ✅ interfaz de comando común + teclado (sirve en todas las fases)
├── fase0/         ✅ medición de velocidad
├── robots/        fase 1: modelos MJCF (Nova de 12 articulaciones, hexápodo, octópodo) y sensores
├── entornos/      fase 1: entorno Gymnasium multiagente (una observación por pata), terrenos, empujones
├── mappo/         fase 2: MAPPO en PyTorch (actor por pata compartido, crítico central, simetría)
├── locomocion/    fases 2–4: entrenamiento, maestro → alumno, percepción, otros cuerpos
├── navegacion/    fase 5: política de navegación, cálculo de holgura, mapas
├── equipo/        fase 6: MAPPO entre robots, coordinador A* + asignación
└── pruebas/       pruebas automáticas de cada módulo
```

Cada carpeta se crea cuando llega su fase, no antes.

## 4. Reglas que se cumplen siempre

- **Reproducible:** cada entrenamiento guarda su configuración, su semilla y su versión del código. Cada figura sale
  de un script.
- **≥ 3 semillas** en todo resultado que se reporte, con media ± desviación.
- **Evaluar en lo nunca visto:** terrenos y mapas separados del entrenamiento.
- **No se pasa de fase** sin cumplir el criterio de "listo" de la fase actual.
- **Ramas y PR:** cada fase en su rama (`proyecto/fase-N-…`) y un Pull Request hacia `main`.
- **Este proyecto va separado de lo demás:** no modifica las carpetas 01–11.

## 5. Siguiente paso: fase 1

1. Nova con las 12 articulaciones móviles y actuadores de impedancia, a partir de
   `03_ROS2/nova_sm3_description/mujoco/nova_sm3_real.xml` (se copia y se modifica la copia; el original no se toca).
2. Sensores: IMU, contacto de pie y rayos.
3. Entorno multiagente con la interfaz de comando.
4. Control por teclado con las marchas nominales de la tesis, como controlador provisional: hito H1.
