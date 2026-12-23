# Cronograma y entregables (enero–diciembre de 2027)

Cada fase tiene **entregables concretos** y un **criterio de "listo"**. No se pasa a la siguiente fase sin
cumplirlo. Las fechas son una propuesta y se ajustan con los resultados de la fase 0.

| Fase | Semanas | Fechas | Objetivo específico |
|---|---|---|---|
| 0 · Viabilidad técnica | 1–2 | 4–15 ene | — |
| 1 · Modelos y comandos | 3–8 | 18 ene – 26 feb | OE1 |
| 2 · Locomoción ciega del cuadrúpedo | 9–21 | 1 mar – 28 may | OE1 |
| 3 · Percepción | 22–30 | 31 may – 30 jul | OE2 |
| 4 · Hexápodo y octópodo | 31–39 | 2 ago – 1 oct | OE2 |
| 5 · Navegación de un robot | 40–43 | 4–29 oct | OE3 |
| 6 · Equipo y coordinador | 44–47 | 1–26 nov | OE3 |
| 7 · Experimentos e informe | 48–52 | 29 nov – 24 dic | OE1–OE3 |

---

## Fase 0: viabilidad técnica (semanas 1–2)
- **Tareas:**
  - instalar MJX y JAX con CUDA en un entorno aparte;
  - medir los pasos por segundo del Nova con 256, 1024 y 4096 mundos, con y sin rayos de profundidad (ya está el
    script `codigo/fase0/medir_mjx.py`);
  - probar MuJoCo Playground con su ejemplo de cuadrúpedo;
  - elegir cómo leer el teclado (visor de MuJoCo o ventana aparte).
- **Entregable E0:** `docs/fase0_resultados.md`, con los pasos/s, la memoria usada y la decisión: MJX o CPU.
- **Listo cuando:** se sabe cuántos robots en paralelo caben y cuánto tardaría un entrenamiento de locomoción.

## Fase 1: modelos y comandos (semanas 3–8)
- **Tareas:**
  - Nova con las **12 articulaciones móviles** (coxas incluidas) y actuadores de impedancia (Kp y Kd por articulación);
  - sensores: IMU, contacto de pie, encoders y rayos;
  - terrenos con currículo: plano, irregular, escalones y huecos; empujones aleatorios;
  - modelos MJCF del hexápodo y del octópodo, **derivados del Nova** (mismas patas y servos);
  - entorno de entrenamiento con la interfaz de comando;
  - control por teclado con las marchas nominales de la tesis como controlador provisional.
- **Entregables:**
  - E1.1: los 3 robots de pie y estables en MuJoCo;
  - E1.2: el Nova manejable con G/T/W y las flechas usando las marchas nominales (video);
  - E1.3: entorno listo para entrenar.
- **Listo cuando:** el teclado cambia de marcha y de dirección sin reiniciar la simulación.

## Fase 2: locomoción ciega del cuadrúpedo (semanas 9–21) · OE1
- **Tareas:**
  - mini-ablación de redes A–D (3 semillas);
  - MAPPO por pata con crítico central, maestro con la altura del terreno, rigidez por pata y marchas por fases;
  - comandos y cambios de marcha aleatorios, empujones y simetría;
  - experimentos:
    - E1: por pata frente a centralizado;
    - E3: rigidez fija frente a aprendida;
    - E4: marchas.
- **Entregables:**
  - E2.1: política de locomoción del Nova;
  - E2.2: **demostración por teclado** con las 3 marchas, transiciones y giros sobre terreno irregular (video);
  - E2.3: resultados de E1, E3 y E4 con gráficas;
  - E2.4: **borrador del artículo 1**, *Locomoción multiagente por pata con impedancia aprendida*.
- **Listo cuando:**
  - ≥ 90 % sin caídas en terreno irregular nunca visto, con empujones;
  - error de velocidad < 20 %;
  - transiciones sin caer en ≥ 90 % de los casos.

## Fase 3: percepción (semanas 22–30) · OE2
- **Tareas:**
  - expertos por terreno (escalones, huecos, saltos);
  - alumno con rayos de profundidad y memoria (GRU), entrenado con DAgger;
  - ajuste fino con RL;
  - experimento E2: con percepción frente a sin percepción.
- **Entregables:**
  - E3.1: política con percepción;
  - E3.2: video subiendo escalones y cruzando huecos;
  - E3.3: resultados de E2.
- **Listo cuando:** ≥ 90 % sin caídas en escalones de evaluación.

## Fase 4: hexápodo y octópodo (semanas 31–39) · OE2
- **Tareas:**
  - el mismo flujo con 6 y 8 patas;
  - probar **un solo agente de pata compartido entre cuerpos** y compararlo con una red por robot;
  - crítico independiente del número de patas.
- **Entregables:**
  - E4.1: 3 robots caminando con sus marchas;
  - E4.2: resultados de la comparación;
  - E4.3: **borrador del artículo 2**, *Agente de pata independiente del cuerpo*.
- **Listo cuando:** los 3 robots cumplen el criterio de la fase 2.

## Fase 5: navegación de un robot (semanas 40–43) · OE3
- **Tareas:**
  - política de navegación (lidar, GPS, plano y cálculo de holgura) que emite comandos;
  - entrenarla primero con un robot simplificado y después con la locomoción congelada;
  - pasillos y puertas de distinto ancho.
- **Entregables:**
  - E5.1: navegación de un robot;
  - E5.2: video pasando puertas de frente, de lado y girado;
  - E5.3: experimento E5 (jerárquico frente a de extremo a extremo).
- **Listo cuando:** ≥ 90 % de llegadas sin choques en mapas nunca vistos.

## Fase 6: equipo y coordinador (semanas 44–47) · OE3
- **Tareas:**
  - MAPPO entre robots;
  - mensajes fijos;
  - coordinador con A* y el algoritmo húngaro;
  - los 4–5 mapas;
  - experimento E6: coordinado frente a sin coordinar.
- **Entregables:**
  - E6.1: el equipo de 3 robots coordinado;
  - E6.2: video en los mapas;
  - E6.3: resultados de E6.
- **Listo cuando:** los 3 robots cumplen sus destinos sin chocar en los 4–5 mapas.

## Fase 7: experimentos e informe (semanas 48–52)
- **Tareas:**
  - repetir lo que falte con ≥ 3 semillas;
  - figuras reproducibles con un script por figura;
  - informe final;
  - código abierto con las versiones fijadas;
  - videos.
- **Entregables:**
  - E7.1: informe final;
  - E7.2: repositorio reproducible;
  - E7.3: **borrador del artículo 3**, *Navegación y coordinación de un equipo heterogéneo de robots con patas*.

---

## Hitos

| Hito | Fecha | Qué se demuestra |
|---|---|---|
| H1 | 26 feb | Nova manejable por teclado con las marchas nominales |
| H2 | 28 may | **Nova que aprende a caminar y se maneja por teclado** (OE1) |
| H3 | 1 oct | 3 robots caminando, con percepción (OE2) |
| H4 | 26 nov | Equipo navegando coordinado (OE3) |
| H5 | 24 dic | Informe y repositorio final |

## Riesgos y planes B

| Riesgo | Plan B |
|---|---|
| MJX no alcanza en la RTX 3050 | Stable-Baselines3 en CPU con menos robots en paralelo; se alargan las fases 2–4 |
| 7,5 GB de RAM | Un robot a la vez, lotes más pequeños |
| MAPPO por pata no converge | Red centralizada (sirve igual como comparación en E1) |
| El octópodo es demasiado lento | Pasa a trabajo futuro; el núcleo queda en cuadrúpedo + hexápodo |
| Las fases se atrasan | Recortar alcance desde el final: primero el coordinador aprendido, luego el octópodo |
