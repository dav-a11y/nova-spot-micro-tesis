# 12 · Proyecto multiagente: robots con patas que caminan, ven y navegan coordinados

> **Proyecto nuevo (iniciado el 23-dic-2026)**, continuación del trabajo de grado. No modifica nada de las carpetas
> 01–11. Todo se desarrolla **en simulación** (MuJoCo).

**En una frase:** un equipo de robots con patas (4, 6 y 8 patas) en el que **cada pata es un agente que aprende a
caminar**, cada robot **navega solo** por mapas con puertas y escalones, y un **coordinador** les reparte los
destinos. Lo central: **varios robots navegando juntos en terreno irregular**.

---

## Objetivos

### Objetivo general
Desarrollar en simulación una **arquitectura de control jerárquica y multiagente basada en aprendizaje por refuerzo**
que permita a robots con patas caminar de forma estable sobre terreno irregular y navegar coordinados hacia los
destinos que se les asignen.

### Objetivos específicos
1. **Locomoción del cuadrúpedo.** Entrenar una política multiagente (un agente por pata, MAPPO) para el cuadrúpedo
   Nova con sus 12 articulaciones móviles, que:
   - aprenda el control de impedancia;
   - ejecute tres marchas (gateo, trote y galope);
   - obedezca comandos de velocidad y giro dados desde el teclado.
2. **Percepción y otros cuerpos.** Agregar percepción del terreno a la locomoción y llevar el mismo esquema al
   hexápodo y al octópodo. Evaluar su estabilidad en escalones y ante empujones.
3. **Navegación y equipo.** Implementar la navegación de cada robot y la coordinación de **varios robots a la vez
   en terreno irregular** (MAPPO entre robots y rutas con A*) en 4–5 mapas, y compararla con alternativas: una red central y una sin jerarquía.

---

## Arquitectura

```
                        COORDINADOR (A* + asignación de destinos)
                                 │ destino y ruta         ▲ mensajes
             ┌───────────────────┼──────────────────────────────┐
             ▼                   ▼                              ▼
       NAVEGACIÓN robot 1   NAVEGACIÓN robot 2   …   (MAPPO entre robots)
       lidar, cámara, GPS, plano, otros robots
             │
             │  COMANDO {vx, vy, giro, altura, marcha}  ◄── en la fase 1 lo da el TECLADO
             ▼
       LOCOMOCIÓN (MAPPO: un agente por pata + crítico central)
       encoders, IMU, contacto de pie, terreno cercano
             │  ángulo objetivo + rigidez de cada articulación (control de impedancia)
             ▼
       MuJoCo: robot de 4, 6 u 8 patas sobre terreno irregular, con empujones
```

- **Dos sistemas independientes que trabajan juntos.** La **locomoción** resuelve *cómo* mover el cuerpo; la
  **navegación** decide *qué* hacer. Se comunican solo mediante el **comando**, que tiene el mismo formato venga del
  teclado, del GPS o de la navegación.
- **La locomoción no sabe a dónde va el robot**, y la **navegación no sabe nada de patas**. Por eso se entrenan por
  separado: primero la locomoción, que luego se congela, y encima la navegación.
- **Es multiagente en dos niveles:** las patas dentro de cada robot y los robots dentro del equipo.

Detalle: [`docs/02_arquitectura_y_redes.md`](docs/02_arquitectura_y_redes.md).

---

## Técnicas elegidas (resumen de la investigación)

| Parte | Técnica | Fuente principal |
|---|---|---|
| Simulador | **MuJoCo en la CPU** (ya instalado, `.venv-mujoco`) + PyTorch; Gazebo/ROS 2 para mostrar | Decisión de la fase 0 |
| Coordinar las patas | MAPPO por pata (programado en PyTorch), crítico central, parámetros compartidos e identificador de pata | Yu et al., NeurIPS 2022; MASQ, 2024 |
| Marchas | Parámetros por fases (frecuencia y desfases) + recompensa periódica | Margolis y Agrawal, CoRL 2022; Siekmann et al., ICRA 2021 |
| Impedancia | Rigidez aprendida por pata | Spoljaric et al., IFAC 2025 |
| Robustez | Actor-crítico asimétrico, empujones, CaT y simetría | DreamWaQ, ICRA 2023; Chane-Sane et al., 2024; Mittal et al., ICRA 2024 |
| Percepción | Maestro → alumno y destilación de expertos | Miki et al., Sci. Robotics 2022; Rudin et al., 2025 |
| Navegación | Jerarquía + cálculo de holgura ("¿cabe y con qué ángulo?") + seguridad alcanzar-evitar | Hoeller et al., Sci. Robotics 2024; He et al., RSS 2024 |
| Equipo | MAPPO entre robots + A* y asignación | Chen et al., 2025 |

Las 28 fuentes, el análisis por fase y el aporte frente al estado del arte están en
[`docs/01_investigacion_estado_del_arte.md`](docs/01_investigacion_estado_del_arte.md).

---

## Fases y cronograma

| Fase | Qué se hace | Meses (2027) | Entregable |
|---|---|---|---|
| 0 | Viabilidad técnica: velocidad de MuJoCo en la CPU, rayos de profundidad | ✅ hecha (23-dic) | [`docs/fase0_resultados.md`](docs/fase0_resultados.md) |
| 1 | Modelos: Nova de 12 articulaciones, sensores, terrenos; interfaz de comando y teclado | ene–feb | Robot de pie y manejable con las marchas nominales |
| 2 | Locomoción ciega: MAPPO por pata, impedancia, 3 marchas, empujones; teclado | mar–may | **Cuadrúpedo manejable por teclado** + informe técnico |
| 3 | Percepción: maestro → alumno, escalones y saltos | jun–jul | Locomoción con percepción en escalones |
| 4 | Hexápodo y octópodo: el mismo agente de pata | ago–sep | 3 robots caminando + informe técnico |
| 5 | Navegación de un robot: pasillos y puertas | oct | Navegación ≥ 90 % sin choques |
| 6 | Equipo y coordinador en los 4–5 mapas | nov | 3 robots coordinados |
| 7 | Experimentos E1–E6, informe y código abierto | dic | Informe final + informe técnico |

Detalle semana a semana, con criterios de "listo" y riesgos:
[`docs/03_cronograma_entregables.md`](docs/03_cronograma_entregables.md).

---

## Bitácora

Lo hecho, con fecha, y el **siguiente paso exacto** están en [`BITACORA.md`](BITACORA.md). Se actualiza en cada avance,
para retomar sin perder el hilo.

## Cómo se desarrolla

Con lo ya instalado (MuJoCo en la CPU, PyTorch y Gymnasium), fase por fase, con el ciclo diseñar → programar → probar →
entrenar → evaluar → registrar → subir. Detalle en [`docs/04_como_se_desarrolla.md`](docs/04_como_se_desarrolla.md).

## Estado actual

| Elemento | Estado |
|---|---|
| Investigación (28 fuentes) y arquitectura | ✅ hecho |
| Interfaz de comando común (`codigo/comandos/interfaz_comando.py`): rangos por marcha, Froude, suavizado, transición por fases | ✅ hecho, con 6 pruebas |
| Teclado → comando (`codigo/comandos/teclado.py`) | ✅ lógica hecha; falta la ventana que lee las teclas (fase 0) |
| Fase 1: modelo `codigo/robots/nova12.xml` + `nova12.py` (12 articulaciones móviles, impedancia variable, IMU, contacto, 12 rayos, empujones, observación por pata) | ✅ hecho, con 5 pruebas: se sostiene de pie y aguanta empujones |
| Diseño de la recompensa: premios positivos, pocos castigos, reglas como fin de episodio ([`docs/05_recompensa.md`](docs/05_recompensa.md)) | ✅ hecho |
| Fase 1: **teclado + marchas nominales (hito H1)**: `codigo/teclado/simulacion_teclado.py`, `codigo/marchas/marchas_nominales.py` | ✅ hecho: cambia de marcha y de dirección sin reiniciar ni caer ([video](videos/h1_teclado_marchas_nominales.mp4)); 15 pruebas |
| Marcha nominal **fluida con los 12 grados de libertad** (coxas activas, vuelo con velocidad continua) y **giro tipo carro** (← → solo giran con ↑ o ↓) | ✅ hecho: coxas 0° → 5,4° por paso; aceleración máx. 405 → 244 rad/s² (trote) |
| Fase 1: **entorno multiagente** `codigo/entornos/locomocion_multiagente.py` (obs. por pata 42 + global 188, acción 4 por pata, recompensa con premios, reglas CaT, comandos y empujones al azar) | ✅ hecho; 20 pruebas; ~1 700 pasos/s por proceso |
| Fase 2: **MAPPO en PyTorch** (`codigo/mappo/`: redes, entrenamiento en paralelo, evaluación) | ✅ funciona: en 10 min las caídas en entrenamiento bajan de 100 % a 8 % ([resultados](corridas/RESULTADOS.md)) |
| Elección del modo de acción | ✅ **residuo** (corrige la marcha nominal); el absoluto aún se cae |
| Fase 2: acelerar la simulación en paralelo y entrenamiento largo | ⏳ siguiente |
| Fase 0: velocidad de simulación en la CPU (`codigo/fase0/medir_cpu.py`) | ✅ hecha: ~15 700 pasos de control/s con 12 procesos; 30 M de pasos ≈ 1 h de simulación |

![Hito H1: el Nova manejado por teclado con las marchas nominales](videos/h1_vista.gif)

```bash
# Manejar el Nova con el teclado (G/T/W marcha, flechas mover, A/Z altura, espacio empujón)
.venv-mujoco/bin/python 12_Proyecto_Multiagente/codigo/teclado/simulacion_teclado.py
# Probar la interfaz de comando
.venv-mujoco/bin/python 12_Proyecto_Multiagente/codigo/comandos/interfaz_comando.py
python3 -m pytest 12_Proyecto_Multiagente/codigo/pruebas -q
# Fase 0: velocidad de la simulación en la CPU (con lo ya instalado)
.venv-mujoco/bin/python 12_Proyecto_Multiagente/codigo/fase0/medir_cpu.py
```

## Estructura

```
12_Proyecto_Multiagente/
├── README.md                         este documento
├── BITACORA.md                       lo hecho con fecha y el siguiente paso
├── docs/
│   ├── 01_investigacion_estado_del_arte.md   28 fuentes, técnica por fase, aporte
│   ├── 02_arquitectura_y_redes.md            sistemas, sensores, comando, redes y por qué
│   ├── 03_cronograma_entregables.md          fases, semanas, entregables, criterios y riesgos
│   ├── 04_como_se_desarrolla.md              herramientas, ciclo de trabajo, orden del código
│   ├── 05_recompensa.md                      premios, castigos pequeños y reglas (CaT)
│   └── fase0_resultados.md                   velocidad de simulación medida en este PC
└── codigo/
    ├── comandos/    interfaz de comando común + teclado
    ├── fase0/       medición de la velocidad de simulación
    ├── robots/      Nova de 12 articulaciones con impedancia y sensores
    ├── marchas/     marchas nominales (controlador provisional y línea base)
    ├── teclado/     simulación manejable con el teclado
    ├── entornos/    entorno multiagente para entrenar (una observación y una acción por pata)
    ├── mappo/       redes, entrenamiento MAPPO y evaluación
    └── pruebas/     pruebas automáticas
```
