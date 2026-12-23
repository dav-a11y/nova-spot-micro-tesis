# Arquitectura y redes neuronales

## 1. Por qué dos sistemas y no una sola red

**Una sola red, de la cámara a los motores**, haría depender cada movimiento de una pata de *todo*: el mapa, el GPS y
los otros robots. El aprendizaje sería caótico, costoso y difícil de depurar.

**Con dos sistemas**, la locomoción depende solo de unas pocas cosas:
- el cuerpo;
- el terreno cercano;
- un **comando** de 4–5 números, que resume lo que decidió la navegación.

Ese "embudo" **acota las posibilidades**. Cada sistema aprende un problema más pequeño, se prueba por separado y se
reutiliza: la misma locomoción sirve para el teclado, el GPS o cualquier navegación.

**En el estado del arte:**
- la jerarquía (percepción → habilidades → navegación) es la forma común cuando hay mapas, rutas o varios robots
  (Hoeller et al., 2024; Xu et al., 2024);
- el enfoque de extremo a extremo se usa sobre todo en parkour (Cheng et al., 2024) y exige mucho más cómputo;
- el experimento E5 compara las dos formas en este proyecto.

## 2. Sistema 1: locomoción completa

| | |
|---|---|
| **Aprende** | Marchas (gateo, trote, galope) y sus transiciones; avanzar, retroceder, ir de lado, girar y agacharse; escalones, terreno irregular y saltos; control de impedancia; recuperarse de empujones |
| **Agentes** | Uno por pata, con parámetros compartidos e identificador de pata; crítico central (MAPPO) |
| **Ve cada pata** | Sus 3 ángulos y velocidades, su acción anterior, el contacto del pie, la IMU del cuerpo, el comando, su fase de marcha, su identificador y la información de sus 2 vecinas (unos 40 valores) |
| **Decide** | Ángulo objetivo de sus 3 articulaciones (coxa, fémur y tibia: **las 12 del robot se mueven, ninguna fija**) + rigidez de la pata; MuJoCo lo aplica como resorte con amortiguador |
| **Decide sola** | Lo que está bajo las patas: escalones, baches y huecos |
| **Se le ordena** | Lo que depende del espacio alrededor: agacharse, ir de lado, girar |
| **Entrenamiento** | Comandos y cambios de marcha **aleatorios dentro del episodio**, currículo de terreno, empujones, aleatorización de dominio y simetría izquierda-derecha |

## 3. El comando: el idioma entre los dos sistemas

`{vx, vy, giro, altura, marcha}`, implementado en `codigo/comandos/interfaz_comando.py`.

- **Marcha por fases, no one-hot.** Cada marcha se define por la frecuencia del paso, el desfase de cada pata, la
  fracción de apoyo y la altura del paso. En una transición los desfases se deslizan por el camino más corto, así
  que el estado intermedio tiene sentido físico.
- **Rangos por marcha.** Galopar muy lento o gatear muy rápido no es razonable. El gestor recorta la velocidad según
  la marcha. Los rangos se validan con el número de Froude, Fr = v²/(g·L), con L = 0,23 m (altura de la cadera del
  Nova).
- **Suavizado.** u_t = u_{t−1} + α(u_objetivo − u_{t−1}), para que no haya giros ni frenazos bruscos.
- **Giro como un carro** (pedido del usuario): solo se gira mientras se avanza o retrocede, y el giro crece con la
  velocidad. Las flechas ← → solas no hacen nada; en reversa el giro cambia de signo, como un carro.
- **Caminata fluida:** el vuelo del pie tiene velocidad continua (curva de Hermite), el levantamiento es sin² y las
  coxas se mueven en cada paso (apertura en el vuelo y cierre en el apoyo).

## 4. Sistema 2: navegación completa

| | |
|---|---|
| **Aprende** | Seguir la ruta; esquivar; girar según el espacio libre; pasar puertas eligiendo frente, ángulo o lado (o "no cabe"); avisar a los demás |
| **Ve** | Lidar (solo **distancias**: no hace mapas por sí mismo), cámara, GPS, plano, siguiente punto de la ruta, otros robots y un **cálculo geométrico de holgura** (ancho del hueco frente a la huella del robot a cada ángulo) |
| **Decide** | El comando para la locomoción + un mensaje fijo ("voy bien", "obstáculo en (x, y)", "bloqueado", "llegué") |
| **Equipo** | Al duplicar el robot, cada navegación es un agente (MAPPO entre robots); encima, el coordinador con A* y el algoritmo húngaro |

## 5. Sensores

| Sensor | Sistema | Para qué |
|---|---|---|
| Encoders | Locomoción | Ángulo de cada articulación |
| IMU | Locomoción | Equilibrio y empujones |
| Contacto de pie | Locomoción | Saber qué pata apoya |
| Profundidad del terreno cercano (rayos) | Locomoción (alumno) | Escalones, baches, suelo u obstáculo |
| Lidar de mayor alcance | Navegación | Paredes, puertas, otros robots |
| GPS | Navegación | Posición en el plano |

## 6. Redes neuronales y por qué

| Red | Entrada | Salida | Capas ocultas | Activación |
|---|---|---|---|---|
| **Actor de cada pata** | ~40 | 4 | **256 → 128 → 64** | ReLU, ReLU, **tanh** |
| **Crítico central** | ~300 (con el terreno real) | 1 | **512 → 256 → 128** | ReLU, ReLU, **tanh** |
| **Alumno con percepción** | Rayos + historia | 4 por pata | Codificador 128 → 64 + **GRU de 128** + actor | ReLU + tanh |
| **Navegación** | ~180 rayos + meta + holgura + otros robots | 5 + mensaje | Codificador 128 → 64 + **256 → 128** | ReLU, **tanh** |

**Por qué así:**
1. **Ancho según la entrada.** La primera capa es varias veces más ancha que la entrada (256 ≈ 6 × 40) y luego se
   angosta hacia la salida: forma piramidal.
2. **3 capas en la locomoción**, por la dificultad: marchas, transiciones, comandos, impedancia, empujones y terreno.
   Una red pequeña de 2 capas de 64 (la que trae Stable-Baselines3 por defecto) se queda corta para tantas tareas a la vez.
   En la literatura de locomoción con PPO lo usual
   es 512-256-128; aquí cada pata tiene su propia red con una entrada más chica, por eso basta la mitad.
3. **ReLU en las capas anchas y tanh en la última oculta**, porque un crítico sin techo
   (todo ReLU) se "come" el gradiente del actor cuando PPO recorta el gradiente. El cierre tanh lo acota.
4. **El crítico es más grande** porque ve todo el robot y el terreno real, y estima el valor de la situación
   completa. No va en el robot, así que su tamaño no cuesta al ejecutar. Para 6 y 8 patas, cada pata se resume con
   una red común y luego se promedia o se usa atención; así el mismo crítico sirve para cualquier número de patas.
5. **El alumno lleva memoria (GRU)** porque, sin ver el terreno perfecto, necesita deducirlo de lo que pasó en los
   últimos instantes (Miki et al., 2022; RMA, 2021).
6. **La navegación tiene 2 capas después del codificador**, porque la decisión es más simple (comando + mensaje) y
   el cálculo de holgura ya viene hecho.
7. **Costo:** el actor de pata tiene unos 52 000 parámetros, compartidos por todas las patas; es liviano para entrenar en
   la CPU con 12 procesos en paralelo.

**Se confirma comparando candidatas** (3 semillas cada una) antes de cada entrenamiento largo:

| Candidata | Capas |
|---|---|
| A | 256 ReLU → 128 tanh |
| **B (propuesta)** | **256 ReLU → 128 ReLU → 64 tanh** |
| C | 512 ReLU → 256 ReLU → 128 tanh |
| D | 256 → 128 → 64 con ELU (la de la literatura) |

Se elige la de **mejor éxito medio, peor semilla aceptable y convergencia más rápida**.

## 7. Reglas de entrenamiento

- La recompensa usa **premios positivos** y pocos castigos pequeños; las reglas prohibidas terminan el episodio
  (ver `05_recompensa.md`).

- Recompensas en escala moderada: decenas o cientos por episodio, no decenas de miles.
- Revisar la **KL del actor** desde el inicio: si queda por debajo de 1e-6, el actor no aprende.
- ≥ 3 semillas en todo, con media ± desviación.
- La recompensa debe castigar la caída, para que el robot no aprenda a caerse pronto.
