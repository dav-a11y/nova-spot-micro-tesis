# Diseño de la recompensa de la locomoción (MAPPO)

**Principio:** el robot debe **ganar por hacerlo bien**, no solo "perder menos". La recompensa de este proyecto es
distinta a la de la tesis, que tenía muchos castigos.

## 1. Por qué no muchos castigos

- **Si casi todo es castigo, la suma por paso queda negativa.** Entonces terminar el episodio pronto (caerse) castiga
  menos que seguir vivo, y la política aprende a caerse antes.
- **Muchos castigos compitiendo** se contradicen entre sí y tapan la señal importante: seguir el comando.
- **Con premios positivos y acotados** (cada uno entre 0 y 1), cada paso bien hecho suma y seguir vivo siempre
  conviene. Es el diseño de la literatura de locomoción con PPO: Rudin et al. (2021), Margolis y Agrawal (2022) y
  CaT (2024).

## 2. Estructura

```
r_paso = máx( 0 ,  Σ premios  −  Σ castigos pequeños )        ← nunca negativa
reglas prohibidas  →  fin del episodio (no castigo)            ← CaT
```

### Premios: lo que se quiere (positivos, de 0 a 1)

Forma: `exp(−error² / σ)`. Vale 1 cuando se cumple perfecto y baja suavemente cuando se aleja.

| Premio | Qué mide | Peso inicial |
|---|---|---|
| Seguir la velocidad | vx y vy pedidas frente a las reales | 1,0 |
| Seguir el giro | Giro pedido frente al real | 0,5 |
| Cumplir la marcha | Cada pata apoya o levanta cuando le toca según su fase (recompensa periódica) | 0,5 |
| Altura del paso | La pata en el aire alcanza la altura de paso de la marcha | 0,2 |
| Cuerpo nivelado | Gravedad vista por la IMU cerca de la vertical | 0,3 |
| Altura del cuerpo | Altura pedida frente a la real | 0,2 |

### Castigos: solo los necesarios, pequeños

| Castigo | Qué evita | Peso inicial |
|---|---|---|
| Energía | Torque × velocidad: moverse sin desperdiciar | 0,0005 |
| Suavidad | Cambios bruscos de la acción entre pasos | 0,01 |
| Rigidez | Usar rigidez alta sin necesidad (impedancia eficiente) | 0,001 |

Con estos pesos, los castigos de un paso típico suman mucho menos que los premios.

### Reglas prohibidas: terminan el episodio (CaT)

En vez de castigarlas, terminan el episodio: el robot pierde todos los premios que habría ganado después. Con premios
positivos, esto pesa más que cualquier castigo.

| Regla | Condición |
|---|---|
| Caída | Cuerpo inclinado más de 45° o cuerpo tocando el suelo |
| Altura | Cuerpo por debajo de 10 cm |
| Límites | Articulación pegada a su tope más de 0,2 s |

Al final de un episodio por tiempo (sin caída) se usa el valor del crítico, para no confundir "se acabó el tiempo"
con "se cayó".

## 3. Escala y verificación

- **Escala:** con ~8 premios de 0 a 1 por paso, la suma por episodio queda en **cientos**, no en decenas de miles.
  Así el crítico no se descontrola y el recorte del gradiente no deja al actor sin aprender.
- **Al empezar cada entrenamiento se revisa:**
  - que la suma por paso sea positiva;
  - qué premio domina;
  - que la KL del actor sea mayor que 1e-6;
  - que la duración de los episodios **suba**: si baja, el robot está aprendiendo a terminar pronto.
- **Los pesos se ajustan** con corridas cortas antes del entrenamiento largo, y cada cambio se anota con fecha.

## 4. Recompensa por pata o compartida

MAPPO cooperativo usa **una recompensa común** para las 4 patas: todas ganan si el robot camina bien. Así ninguna
pata "se lleva el mérito" a costa de las otras.

El único término que se calcula por pata es "cumplir la marcha". Se promedia entre las patas y se suma al total.
