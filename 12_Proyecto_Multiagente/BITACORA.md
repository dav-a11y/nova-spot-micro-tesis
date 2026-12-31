# Bitácora del proyecto multiagente

Registro con fecha de lo hecho y del **siguiente paso exacto**, para retomar sin perder el hilo (al apagar el PC o
empezar otra conversación). Lo más reciente va arriba.

---

## ▶ SIGUIENTE PASO
**31-dic, 17:10: terreno semilla 1 TERMINADA. Cumple la meta de la fase 2** (tabla en `corridas/RESULTADOS.md`).
- Caídas con 6 cm de desnivel: 10 / 0 / 0 % (gateo / trote / galope); con 2 y 4 cm, 0 %. Antes de entrenar en
  terreno eran 50 / 0 / 80 % con 6 cm.
- Error de velocidad ≤ 0,057 m/s.
- **Próximo:**
  1. Semillas 2 y 3 en terreno (~4,5 h, con el cargador conectado):
     `nohup setsid 12_Proyecto_Multiagente/codigo/mappo/cola_terreno.sh 130 0.06 12_Proyecto_Multiagente/corridas/estable_B_s3/politica.pt "" 2 3 &`
  2. Experimentos de la fase 2:
     - E1: por pata frente a centralizado;
     - E3: rigidez fija frente a aprendida;
     - transiciones entre marchas (meta ≥ 90 % sin caer).
  3. Video por teclado en terreno:
     `simulacion_teclado.py --politica corridas/terreno_B_s1/politica.pt --terreno 0.04`

**31-dic, 14:42: terreno irregular (fase 2, locomoción ciega).**
- `nova12.xml` tiene un mapa de alturas de 16 × 16 m con celdas de 5 cm.
  - `Configuracion(terreno_max=…)` genera un relieve nuevo en cada episodio: lomas, baches y rugosidad, con el
    inicio plano.
  - La altura del cuerpo y la de los pies se miden respecto al suelo de debajo.
  - El choque con el terreno se decide al compilar el modelo (`Nova12(terreno=True)`). Activarlo después no tiene
    efecto, porque MuJoCo arma la tabla de colisiones al compilar.
- `evaluar.py --terreno`, `entrenar.py --terreno --std-inicial` y `simulacion_teclado.py --politica` (manejar la
  política entrenada con el teclado).
- **Red B entrenada en plano, probada en terreno** (10 episodios, `corridas/terreno_base`):
  | Desnivel | Caídas: gateo / trote / galope |
  |---|---|
  | 2 cm | 0 / 0 / 10 % |
  | 4 cm | 10 / 0 / 50 % |
  | 6 cm | 50 / 0 / 80 % |

  La marcha nominal cae en el 100 % de los galopes con cualquier desnivel. **Hace falta entrenar en terreno.**
- **Corriendo:** `cola_terreno.sh 130 0.06 corridas/estable_B_s3/politica.pt "19:00" 1 2 3`.
  - Parte de B s3, con desnivel al azar entre 0 y 6 cm y σ = 0,2.
  - La semilla 1 termina hacia las 16:58. Las semillas 2 y 3 no alcanzan antes de las 19:00 y quedan pendientes
    (mismo comando).
- Meta de la fase: ≥ 90 % sin caídas en terreno nunca visto, con empujones.

**31-dic, 14:20: comparación de redes A–D TERMINADA (3 semillas por red). Red elegida: B.**
- Tabla en `corridas/RESULTADOS.md`. C s3 se cortó por un apagado a las 08:24 y se repitió desde cero.
- **Siguiente fase:** terreno irregular con la red B y, después, varios robots navegando juntos.
- Antes de eso, conviene grabar el video de la política por teclado (`--politica`).
- Siguen pendientes los parámetros reales de servos y masas, que dará el usuario.

**30-dic, 18:55.** Terminaron A s2, C s2 y D s2, y la cola se detuvo sola a las 18:46.
- **Resultado: la red B es la mejor en las 3 marchas** (tabla en `corridas/RESULTADOS.md`). Decisión provisional: B.
- **Próximo:** lanzar las semillas 3 de A, C y D, unas 6,5 h con el cargador conectado:
  `nohup setsid 12_Proyecto_Multiagente/codigo/mappo/cola_redes.sh 130 12 5 "A C D" 3 &`
  Luego cerrar la tabla con 3 semillas por red y pasar a terreno irregular con la red elegida.

**30-dic, estado a las 12:16.**
- Terminadas: C s1 y D s1.
- Cortadas por apagones del PC y repetidas desde cero: C s1 en el minuto 62 y A s2 en el 79. Causa probable: la
  batería se agotó con el cargador desconectado.
- Hoy corren A s2, C s2 y D s2. D s2 termina hacia las 18:47 y la cola se detiene sola ahí, porque el usuario no
  supervisa después de las 19:00.
- **Faltan A s3, C s3 y D s3.** Se relanzan con el mismo comando (salta lo ya hecho):
  `nohup setsid 12_Proyecto_Multiagente/codigo/mappo/cola_redes.sh 130 12 5 "A C D" 3 &`

**30-dic: corre la comparación de redes A–D.**
- La cola `cola_redes.sh 130 12 5 "A C D" 1 2 3` arrancó a las 05:03 con 7 corridas de ~2 h 13 min cada una.
  En orden: C s1, D s1, A s2, C s2, D s2, A s3, C s3, D s3.
- Debe terminar hacia las 20:40 del 30-dic. El avance queda en `corridas/cola.log`.
- Si se corta (por un reinicio, por ejemplo), basta volver a lanzar el mismo comando:
  `nohup setsid 12_Proyecto_Multiagente/codigo/mappo/cola_redes.sh 130 12 5 "A C D" 1 2 3 &`
  La cola salta las corridas ya evaluadas y repite la que quedó cortada.
- Al terminar:
  - tabla media ± desviación de A, B, C y D en `corridas/RESULTADOS.md`;
  - elegir la red.
- Después: video de la política por teclado (`--politica`).
- **Pendiente para el paso a robot real (decisión del usuario, 29-dic):** el modelo no limita el torque de los
  actuadores (sin `forcerange`) y las masas e inercias son estimaciones. Por ahora se deja así; el usuario dará después
  los parámetros reales de los servos y piezas para ajustarlos y preparar el paso de simulación a robot real.

---

## 29-dic-2026: 3 semillas de la red B y red A semilla 1
- La semilla 3 de B se cortó por un reinicio del PC. Se descartó y se repitió completa.
- **Red B, 3 semillas (~35 M de pasos cada una):** 0 % de caídas en gateo, trote y galope con las 3 semillas.
  - Error de velocidad: 0,022 ± 0,004 en gateo, 0,028 ± 0,003 en trote y 0,036 ± 0,002 m/s en galope.
  - Frente a la semilla sin estabilizar del 27-dic, el error baja a la mitad o menos y el galope ya no se cae.
- Se reporta la política final: `politica_mejor` cae en el 20 % del trote en la semilla 1.
- **Red A, semilla 1:** no se cae, pero sigue peor el comando. En galope, el error de velocidad es 0,105 m/s (B: 0,033).
- Tablas en `corridas/RESULTADOS.md`.

## 29-dic-2026: prueba de MJX en la GPU → se sigue en la CPU
- Por pedido del usuario se reconsideró MJX (descartado el 23-dic). Instalado en un entorno aparte `.venv-mjx`
  (JAX 0.6.2, MJX 3.9.0); `.venv-mujoco` no se tocó. Prueba: `codigo/fase0/medir_mjx.py`.
- **Resultado:** en la RTX 3050 de portátil, MJX da como máximo ~6 000 pasos de control/s (solo pies y cuerpo
  chocan, 1 024 robots) y ~2 000 con terreno irregular, frente a ~15 700 de la CPU. **No compensa: se sigue en la
  CPU.** Detalle en `docs/fase0_resultados.md`.

## 29-dic-2026: entrenamiento estabilizado y cola de 3 semillas
- `entrenar.py`:
  - σ mínima de la acción, `--std-min 0.1`;
  - tasa de aprendizaje que baja lineal hasta el 10 %, `--lr-final 0.1`;
  - parada temprana de las épocas si la KL pasa de 1,5 × 0,02 (`--kl-objetivo`);
  - guarda también `politica_mejor.pt` (mayor retorno medio de los últimos 100 episodios);
  - registra `lr_factor` y `minilotes_hechos`.
- Configuración para aprovechar todo el PC: **12 procesos × 5 entornos ≈ 4 600 pasos/s** (11×4: 4 160; 12×4:
  4 285). La GPU no se usa: el PyTorch instalado es solo para CPU y no se descarga nada.
- `cola_semillas.sh`: entrena varias semillas seguidas y evalúa cada una.

## 27-dic-2026: entrenamiento largo, semilla 1
- `corridas/largo_residuo_B_s1`: 130 min, 15,6 M de pasos (el PC estuvo ocupado con otros programas desde el
  minuto 20 y la velocidad bajó a ~1 800 pasos/s).
- **Evaluación:** gateo y trote mucho mejores (error de velocidad 0,038 y 0,058 m/s, 0 % de caídas); **el galope
  empeora** (20 % de caídas, antes 0 % con 10 min).
- **Diagnóstico:** la recompensa se estanca desde el minuto 20; la σ de la acción baja sin freno (0,40 → 0,07) y la
  KL y la fracción recortada suben (hasta 0,26): al final la política se desestabiliza (caídas en entrenamiento
  6 % en el minuto 80 → 19 % al final). El mejor punto se perdió porque solo se guarda la última política.
- **Decisión:** no lanzar las semillas 2 y 3 con esta configuración; primero estabilizar (ver SIGUIENTE PASO).

## 26-dic-2026: simulación en paralelo 4 veces más rápida
- **Diagnóstico:** un entorno solo da ~1 700 pasos/s, pero el MAPPO con 6 entornos llegaba a ~930 pasos/s. La
  causa era la sincronización en cada paso: los procesos esperaban a la red y la red a los procesos.
- **Cambio** (`codigo/mappo/entornos_paralelos.py`):
  - cada proceso maneja **varios entornos** (por defecto 11 procesos × 4 = 44 entornos);
  - cada proceso ejecuta **su propia copia del actor** durante los 128 pasos de la iteración y devuelve la
    trayectoria entera;
  - el crítico se evalúa después **en un solo lote**, incluido γ·V(s_final) de los truncados;
  - la actualización usa 3 hilos (con 6 o 12 hilos es más lenta por el hyperthreading).
  - El algoritmo es el mismo: las redes no cambian durante la recolección. La prueba
    `test_entornos_paralelos.py` comprueba que la trayectoria es idéntica a la del bucle local.
- **Resultado:** 6 × 1 entornos: 1 330 pasos/s → **11 × 4: ~4 050 pasos/s** (recolección 0,9 s + actualización
  0,5 s por iteración de 5 632 pasos). Con 11 × 6 da ~4 400, pero con lotes más grandes por iteración.
- Opciones nuevas de `entrenar.py`: `--procesos`, `--entornos` (por proceso), `--hilos-actualizacion`; el registro
  ahora guarda `s_recoleccion` y `s_actualizacion`. Pasan 22 pruebas.
- **Corrida de 10 min acelerada** (`corridas/acelerado_10min`, 2,48 M de pasos): 0 % de caídas en las 3 marchas en
  la evaluación con empujones. **El galope ya no cae** (antes 100 %); el error de velocidad del trote baja de 0,239
  a 0,120 m/s; el giro empeora un poco (gateo 0,091 → 0,127). Detalle en `corridas/RESULTADOS.md`.
- **Documentos:** el README y `docs/01` (§5, ahora "Aporte frente al estado del arte") destacan que el objetivo final
  son **varios robots navegando juntos en terreno irregular**; §5 anota antecedentes de políticas independientes del
  cuerpo que hay que revisar antes de la fase 4. Los entregables de texto pasan a ser informes técnicos por fase.

## 23-dic-2026 (noche, 2): MAPPO funcionando y elección del modo de acción
- **MAPPO en PyTorch** (`codigo/mappo/`):
  - redes: actor por pata compartido 256-128-64 (ReLU, ReLU, tanh) y crítico central 512-256-128;
  - entrenamiento en procesos paralelos, con optimizadores y recortes separados para actor y crítico;
  - valor y observaciones normalizados; γ·V(s_final) al truncar;
  - registro de la KL, la duración y las caídas.
  - `evaluar.py` mide caídas y errores de velocidad y giro por marcha, y graba video.
- **Corridas de 10 min (`corridas/RESULTADOS.md`):**
  - **residuo:** caídas en entrenamiento de 100 % a 8 %; en evaluación, el gateo reduce a la mitad su error de
    velocidad y a un tercio el de giro;
  - **absoluto:** sigue cayendo. **Se elige "residuo".**
- **Problema conocido:** el galope de la marcha nominal cae siempre antes de 15 s; el MAPPO de 10 min aún no lo
  corrige.
- **Dinámica y cinemática:** MuJoCo resuelve la dinámica completa del cuerpo rígido (masas, inercias, contactos,
  gravedad y actuadores con impedancia) de las 12 articulaciones; la cinemática directa es de MuJoCo y la inversa,
  analítica (`marchas_nominales.py`). Diferencias encontradas:
  - el modelo del proyecto parte de `03_ROS2/.../mujoco/nova_sm3_real.xml` (geometría medida el 20-oct: cuerpo de
    265 mm, tibia de 135 + 20 mm de pie);
  - el URDF de ROS 2 (`nova_sm3.urdf.xacro`) es anterior: cuerpo de 230 mm, tibia de 136 mm, masa de tibia 0,11 kg
    frente a 0,14;
  - las masas e inercias son estimaciones en los dos.
  - **Pendiente:** un URDF propio del proyecto, coherente con `nova12.xml`, para mostrarlo en Gazebo al final (sin
    tocar el de la tesis).

## 23-dic-2026 (noche): caminata fluida, giro tipo carro y entorno multiagente
- **Caminata fluida con los 12 grados de libertad** (pedido del usuario):
  - las coxas se mueven en cada paso (antes 0°, ahora 5,4°);
  - el vuelo del pie tiene velocidad continua (Hermite) y el levantamiento es sin²;
  - el reloj de fase se acumula, así que no salta al cambiar de marcha;
  - la aceleración máxima bajó de 405 a 244 rad/s² en trote;
  - las alturas de paso se subieron ×1,5, porque con sin² el pie se arrastraba.
- **Giro como un carro** (pedido del usuario): ← → solas no hacen nada; se gira solo con ↑ o ↓, y más cuanto más
  rápido; en reversa el giro cambia de signo. Igual en los comandos de entrenamiento (`girar_en_sitio=False`).
- **Entorno multiagente** `codigo/entornos/locomocion_multiagente.py`:
  - observación por pata de 42 valores (con el reloj de fase) y global de 188 para el crítico, con velocidad real,
    rayos y rigideces;
  - acción de 4 por pata: 3 articulaciones + rigidez;
  - modo "residuo" (sobre la marcha nominal) o "absoluto";
  - recompensa de docs/05: premios, castigos pequeños, suma ≥ 0;
  - reglas CaT: inclinación > 45°, cuerpo < 10 cm, cuerpo en el suelo, tope > 0,2 s;
  - comandos, marcha y empujones al azar;
  - unos 1 700 pasos/s por proceso.
- Pasan 20 pruebas. Video H1 regrabado: ahora retrocede de verdad y el galope avanza.

## 23-dic-2026 (tarde): hito H1
- **Teclado + marchas nominales (H1 cumplido):**
  - `codigo/marchas/marchas_nominales.py`: fases por pata, largo de paso según el comando (avance, lateral y giro),
    cinemática inversa de fémur y tibia, y coxa para lo lateral;
  - `codigo/teclado/simulacion_teclado.py`: ventana de Tk con G/T/W, flechas, A/Z y espacio; también funciona sin
    ventana, con un guion, y graba video;
  - video: `videos/h1_teclado_marchas_nominales.mp4`. Pasan 15 pruebas.
- **Resultado honesto:** el teclado y los cambios de marcha funcionan **sin reiniciar y sin caer**. Pero la marcha
  nominal, sin aprendizaje, sigue mal el comando:
  - el trote avanza unos 0,1 m/s cuando se le piden 0,3;
  - el gateo avanza poco;
  - el galope casi no avanza;
  - al retroceder en gateo, el robot avanza un poco.
  Es lo esperado de un controlador fijo sin realimentación. **Justifica el MAPPO** y queda como línea base para
  compararlo.

## 23-dic-2026
- **Inicio del proyecto (PR #18):** objetivos (uno general y tres específicos), arquitectura, redes y su porqué,
  investigación de 28 fuentes y cronograma de 2027.
- **Fase 0 hecha (PR #19):** MuJoCo en la CPU con lo ya instalado (`.venv-mujoco`), unos 15 700 pasos de control/s
  con 12 procesos. **Decisión: no se instala nada nuevo** (sin MJX ni JAX); MAPPO se programa en PyTorch.
- **Fase 1, parte 1 (PR #21):** modelo `robots/nova12.xml` + `nova12.py` (12 articulaciones móviles, impedancia
  variable, IMU, contacto, 12 rayos, empujones, observación por pata). Pasan 5 pruebas. Diseño de la recompensa en
  `docs/05_recompensa.md`.

**Decisiones del usuario que se mantienen:**
- **Este proyecto va separado de la ablación (sección 11):** no se mezclan en PR ni en documentos.
- **Solo herramientas ya instaladas:** MuJoCo, PyTorch, Gymnasium, Stable-Baselines3; Gazebo/ROS 2 para mostrar.
- **Recompensa con premios positivos y pocos castigos,** no como la de la tesis. Las reglas prohibidas terminan el
  episodio.

## Cómo retomar
```bash
cd ~/Documents/LabRobotica && git pull origin main
PYTHONPATH=$(python3 -c "import pytest,os;print(os.path.dirname(os.path.dirname(pytest.__file__)))") \
  .venv-mujoco/bin/python -m pytest 12_Proyecto_Multiagente/codigo/pruebas -q   # todo debe pasar (con MuJoCo)
```
Leer **SIGUIENTE PASO** (arriba) y seguir el ciclo de `docs/04_como_se_desarrolla.md`. Al terminar cada avance,
actualizar esta bitácora en el mismo PR.
