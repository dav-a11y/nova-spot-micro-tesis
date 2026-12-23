# Bitácora del proyecto multiagente

Registro con fecha de lo hecho y del **siguiente paso exacto**, para retomar sin perder el hilo (al apagar el PC o
empezar otra conversación). Lo más reciente va arriba.

---

## ▶ SIGUIENTE PASO
**Fase 2: acelerar y entrenar en serio.**
1. **Acelerar la simulación en paralelo:** ahora da unos 930 pasos/s con 6 entornos; el cuello de botella es el
   paso a paso por tubería. Hacer que cada proceso trabaje con varios entornos y que la red corra en lote. Meta:
   ≥ 4 000 pasos/s.
2. **Entrenamiento largo**, modo residuo, red B, 3 semillas (al menos 20–30 M de pasos). Vigilar el galope (hoy
   cae siempre) y la velocidad del trote (avanza poco).
3. **Ajustar los pesos de la recompensa** si un premio domina, con corridas cortas, anotando cada cambio.
4. **Después:** comparación de redes A–D con 3 semillas y video de la política por teclado (`--politica`).

---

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
python3 -m pytest 12_Proyecto_Multiagente/codigo/pruebas -q        # todo debe pasar
```
Leer **SIGUIENTE PASO** (arriba) y seguir el ciclo de `docs/04_como_se_desarrolla.md`. Al terminar cada avance,
actualizar esta bitácora en el mismo PR.
