# Bitácora del proyecto multiagente

Registro con fecha de lo hecho y del **siguiente paso exacto**, para retomar sin perder el hilo (al apagar el PC o
empezar otra conversación). Lo más reciente va arriba.

---

## ▶ SIGUIENTE PASO
**Fase 1: entorno multiagente para entrenar (`codigo/entornos/`).**
1. `entornos/locomocion_multiagente.py`: entorno con una observación por pata (`Nova12.observacion_pata`), una
   observación global para el crítico (las 4 patas + altura del terreno real + velocidad real) y una acción por pata
   (3 ángulos + rigidez). La acción es un **residuo sobre la marcha nominal** o un ángulo absoluto: decidirlo con
   una corrida corta de cada opción.
2. Recompensa de `docs/05_recompensa.md`: premios exp(−e²/σ), castigos pequeños, suma ≥ 0 y reglas CaT como fin
   de episodio.
3. Comandos y cambios de marcha **aleatorios dentro del episodio**, empujones aleatorios y currículo de terreno
   (empezar en plano).
4. Pruebas: observaciones bien formadas, recompensa ≥ 0, episodio que termina al caer y que se trunca por tiempo.

Después: `codigo/mappo/` (MAPPO en PyTorch: actor por pata compartido 256-128-64 ReLU-ReLU-tanh y crítico central
512-256-128).

---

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
