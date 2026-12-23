# Investigación del estado del arte y arquitectura del flujo de trabajo

**Proyecto multiagente de robots con patas** · 23-dic-2026 

**Objetivo de este documento:**
1. Reunir **fuentes oficiales** del tema: artículos en conferencias o revistas arbitradas, y preprints de arXiv de
   grupos reconocidos, con su código cuando existe.
2. A partir de ellas, definir la **arquitectura del flujo de trabajo**.
3. Elegir, **para cada fase, la técnica más adecuada**, con tres criterios:
   - novedad;
   - **reproducibilidad** (código abierto, simulador libre, que corra en una RTX 3050);
   - **peso publicable**.

> **Nota de rigor:** las fuentes se revisaron por su resumen, su página oficial y su repositorio. Antes de citar cifras
> concretas en un artículo hay que leer cada trabajo completo. Las marcadas *preprint* no han pasado revisión por pares
> (o no se encontró dónde se publicaron).

---

## 1. Fuentes (28)

### A. Multiagente y PPO
1. Yu, Velu, Vinitsky, Wang, Bayen, Wu. *The Surprising Effectiveness of PPO in Cooperative Multi-Agent Games* (MAPPO). **NeurIPS 2022**.
   - https://arxiv.org/abs/2103.01955
   - Código: github.com/marlbenchmark/on-policy
2. *MASQ: Multi-Agent Reinforcement Learning for Single Quadruped Robot Locomotion*. Cada pata es un agente (MAPPO con entrenamiento centralizado y ejecución descentralizada). Preprint 2024.
   - https://arxiv.org/abs/2408.13759
3. Wang, Sagawa, Yoshiyasu. *Learning Quadrupedal Locomotion with Each Leg as an Agent (MARL + Riemannian motion policies)*. **Robotics (MDPI) 13(6):86, 2024**.
   - https://mdpi.com/2218-6581/13/6/86

### B. Entrenamiento masivo en GPU y simuladores
4. Rudin, Hoeller, Reist, Hutter. *Learning to Walk in Minutes Using Massively Parallel Deep RL* (legged_gym). **CoRL 2021, PMLR 164**.
   - https://arxiv.org/abs/2109.11978
5. Zakka et al. (Google DeepMind). *MuJoCo Playground* (MJX y MuJoCo Warp en GPU, transferencia directa al robot real). Preprint 2025.
   - https://arxiv.org/abs/2502.08844
   - Código: github.com/google-deepmind/mujoco_playground
6. Mittal et al. (NVIDIA). *Isaac Lab: A GPU-Accelerated Simulation Framework for Multi-Modal Robot Learning*. Preprint, nov. 2025.
   - https://arxiv.org/abs/2511.04831

### C. Locomoción robusta: maestro → alumno y adaptación
7. Lee, Hwangbo, Wellhausen, Koltun, Hutter. *Learning Quadrupedal Locomotion over Challenging Terrain*. **Science Robotics 2020**. Es el origen del maestro → alumno en locomoción; citado por [8].
8. Miki, Lee, Hwangbo, Wellhausen, Koltun, Hutter. *Learning Robust Perceptive Locomotion for Quadrupedal Robots in the Wild*. **Science Robotics 2022**.
   - https://arxiv.org/abs/2201.08117
9. Kumar, Fu, Pathak, Malik. *RMA: Rapid Motor Adaptation for Legged Robots*. **RSS 2021**.
   - https://arxiv.org/abs/2107.04034
10. Nahrendra, Yu, Myung. *DreamWaQ: Implicit Terrain Imagination* (actor-crítico asimétrico). **ICRA 2023**.
    - https://arxiv.org/abs/2301.10602
11. *DreamWaQ++: Obstacle-Aware Quadrupedal Locomotion with Resilient Multi-Modal RL*. Preprint 2024.
    - https://arxiv.org/abs/2409.19709

### D. Marchas, transiciones y ritmo
12. Margolis, Agrawal. *Walk These Ways: Multiplicity of Behavior* (una política, marchas parametrizadas). **CoRL 2022, PMLR 205**.
    - https://arxiv.org/abs/2212.03238
    - Código: gmargo11.github.io/walk-these-ways
13. Siekmann, Godse, Fern, Hurst. *All Common Bipedal Gaits via Periodic Reward Composition*. **ICRA 2021**.
    - https://arxiv.org/abs/2011.01387
14. Bellegarda, Ijspeert. *CPG-RL: Learning Central Pattern Generators for Quadruped Locomotion*. **IEEE RA-L 7(4), 2022**.
    - https://arxiv.org/abs/2211.00458
15. Bellegarda, Shafiee, Ijspeert. *Visual CPG-RL*. **ICRA 2024**.
    - https://arxiv.org/abs/2212.14400
16. Fu, Kumar, Malik, Pathak. *Minimizing Energy Consumption Leads to the Emergence of Gaits* (marchas comparadas con animales usando el número de Froude). **CoRL 2021**.
    - https://arxiv.org/abs/2111.01674
17. Yang et al. *Fast and Efficient Locomotion via Learned Gait Transitions*. **CoRL 2021**.
    - https://arxiv.org/abs/2104.04644
18. Liang et al. *Adaptive Energy Regularization for Autonomous Gait Transition* (Go1). **ICRA 2025**.
    - https://arxiv.org/abs/2403.20001

### E. Impedancia, restricciones y simetría
19. Spoljaric, Yan, Lee. *Variable Stiffness for Robust Locomotion through RL* (rigidez como acción: por articulación, por pata o híbrida). **IFAC 2025**.
    - https://arxiv.org/abs/2502.09436
20. Chane-Sane et al. *CaT: Constraints as Terminations for Legged Locomotion RL* (Solo-12). Preprint 2024 / LAAS-CNRS.
    - https://arxiv.org/abs/2403.18765
21. Mittal et al. *Symmetry Considerations for Learning Task Symmetric Robot Policies*. **ICRA 2024**.
    - https://arxiv.org/abs/2403.04359
22. Su et al. *Leveraging Symmetry in RL-based Legged Locomotion Control*. **IROS 2024**.
    - https://arxiv.org/abs/2403.17320

### F. Percepción, habilidades y parkour
23. Hoeller, Rudin, Sako, Hutter. *ANYmal Parkour: Learning Agile Navigation* (percepción + habilidades + navegación). **Science Robotics 2024**.
    - https://arxiv.org/abs/2306.14874
24. Rudin, He, Aurand, Hutter. *Parkour in the Wild: Multi-expert Distillation and RL Fine-tuning*. Preprint, mayo 2025.
    - https://arxiv.org/abs/2505.11164
25. Zhuang et al. *Robot Parkour Learning* (habilidades separadas → destilación DAgger con visión). **CoRL 2023**.
    - https://arxiv.org/abs/2309.05665
    - Código: github.com/ZiwenZhuang/parkour
26. Cheng, Shi, Agarwal, Pathak. *Extreme Parkour with Legged Robots* (de extremo a extremo con cámara de profundidad). **ICRA 2024**.
    - https://arxiv.org/abs/2309.14341

### G. Navegación, espacios estrechos y varios robots
27. He, Zhang, Xiao, He, Liu, Shi. *Agile But Safe (ABS): Learning Collision-Free High-Speed Legged Locomotion*. **RSS 2024**.
    - https://arxiv.org/abs/2401.17583
    - Código: github.com/LeCAR-Lab/ABS
28. Xu, Raj, Xiao, Stone. *Dexterous Legged Locomotion in Confined 3D Spaces with RL* (planificador de poses + política RL; túneles y huecos). **ICRA 2024**.
    - https://arxiv.org/abs/2403.03848

### Complementarias (consultadas, no cuentan entre las 28)
- Chen et al. *Decentralized Navigation of a Cable-Towed Load using a Quadrupedal Robot Team via MARL*, 2025. https://arxiv.org/abs/2503.18221. Equipo de cuadrúpedos con entrenamiento centralizado y ejecución descentralizada, en pasajes estrechos.
- *Wheeled-legged quadruped teams with decentralized MARL*, 2024. https://arxiv.org/abs/2402.18345
- Liu et al. *Natural and Robust Hexapod Locomotion via Motion Priors*, 2025. https://arxiv.org/abs/2511.03167. Hexápodo real con actor-crítico asimétrico.
- Yang et al. *Terrain-adaptive CPG with RL for Hexapod Locomotion*, 2023. https://arxiv.org/abs/2310.07744
- Revisión: *RL for Quadrupedal Locomotion: Current Advancements and Future Perspectives*, 2024. https://arxiv.org/abs/2410.10438
- Técnicas emergentes 2025–26 (preprints): difusión como prior de movimiento y transformers para locomoción multimarcha. Por ejemplo, Multi-Loco (https://arxiv.org/abs/2506.11470) y Unified Locomotion Transformer (https://arxiv.org/abs/2503.08997).

---

## 2. Qué dice el estado del arte (en 8 puntos)

1. **Entrenamiento masivo en GPU es el estándar.** Miles de robots en paralelo [4–6]. MuJoCo Playground [5] es abierto, usa
   MuJoCo (el mismo simulador de la tesis) y entrena locomoción en una sola GPU en minutos u horas.
2. **El maestro con información privilegiada → alumno con sensores reales es la técnica dominante** para que la
   locomoción sea robusta y use percepción [7, 8, 9]. El actor-crítico asimétrico (el crítico ve el terreno real y el
   actor no) es la versión simple [10].
3. **Una sola política puede hacer muchas marchas si recibe parámetros de marcha** (frecuencia, desfase entre patas,
   altura del paso) [12]. Las marchas se describen bien con **fases y recompensas periódicas** [13] o con **osciladores
   CPG** [14, 15].
4. **El número de Froude se usa para analizar y validar** qué marcha conviene a cada velocidad [16]. Algunos trabajos
   lo usan para decidir transiciones, pero no hace falta en una política aprendida [17, 18].
5. **La impedancia variable aprendida (rigidez como acción) es muy reciente** [19]. La rigidez **por pata** mejora el
   seguimiento de velocidad y la recuperación ante empujones.
6. **Las habilidades se entrenan como expertos y luego se destilan en una sola política** [24, 25]. La destilación sola
   rinde menos que cada experto, y por eso se agrega un **ajuste fino con RL** al final [24].
7. **Para navegar, lo común es una jerarquía:**
   - percepción → habilidades → navegación [23];
   - un planificador encima de una política RL de locomoción [28];
   - para evitar choques a alta velocidad, una política ágil más un "valor alcanzar-evitar" [27].
8. **Multiagente por pata ya se publicó** [2, 3] y **multiagente entre robots también** (complementarias). Lo que
   **no se encontró es la combinación** de multiagente por pata + impedancia aprendida + marchas con transiciones +
   equipo de robots con distinto número de patas.

---

## 3. Arquitectura del flujo de trabajo

```
 FASE 0  Viabilidad técnica ─► velocidad de MuJoCo en la CPU (hecho: ~15 700 pasos/s)
    │
 FASE 1  Modelos y entorno ─► Nova de 12 articulaciones (coxas móviles), hexápodo y octópodo derivados del Nova,
    │                         sensores (encoders, IMU, contacto, rayos de profundidad), terrenos con currículo
    │
 FASE 2  Locomoción ciega con comandos (MAESTRO)
    │      MAPPO por pata + crítico central (con información privilegiada)
    │      acción = ángulo objetivo + rigidez por pata (impedancia)
    │      comando = [vx, vy, giro, altura, parámetros de marcha por fases]
    │      comandos y cambios de marcha aleatorios dentro del episodio
    │      empujones + aleatorización de dominio + simetría
    │      ► CONTROL POR TECLADO para probarla (G/T/W + flechas, comandos suavizados)
    │
 FASE 3  Locomoción con percepción (ALUMNO)
    │      expertos por terreno/habilidad (escalones, huecos, saltos) ─► destilación DAgger
    │      ─► ajuste fino con RL; el alumno usa rayos de profundidad + IMU + encoders + contacto
    │
 FASE 4  Otros cuerpos: el mismo flujo en el hexápodo y el octópodo
    │      (prueba de "un solo agente de pata" compartido entre cuerpos)
    │
 FASE 5  Navegación de un robot ─► el comando ya no viene del teclado sino de la navegación
    │      entrada: rayos del lidar, GPS, meta y siguiente punto de la ruta; salida: comando + mensaje
    │      cálculo geométrico de "¿cabe y con qué ángulo?" como entrada; seguridad con alcanzar-evitar
    │
 FASE 6  Equipo ─► MAPPO entre robots (cada robot es un agente) + coordinador (A* + asignación)
    │
 FASE 7  Experimentos comparativos, informe, código abierto y videos
```

**La interfaz que une todo** es el comando, siempre con el mismo formato sin importar su origen:
`{vx, vy, giro, altura, marcha (frecuencia, desfases, altura del paso)}`. Puede venir del teclado, de la
navegación o de cualquier otro controlador.

---

## 4. Técnica recomendada por fase

Columnas: **Elegida** = la que proponemos; **Alternativa** = plan B o grupo de comparación; **Novedad** = cuánto aporta
al estado del arte (★ baja, ★★ media, ★★★ alta); **Reproducible** = código abierto y viable en una RTX 3050.

| Fase | Elegida | Por qué (fuentes) | Alternativa | Novedad | Reproducible |
|---|---|---|---|---|---|
| 0–1 Simulador | **MuJoCo en la CPU, con lo ya instalado** (decisión del 23-dic; ver `fase0_resultados.md`). MJX/Playground en la GPU queda como opción futura | Abierto, mismo motor que la tesis, locomoción en una GPU [5] | Isaac Lab [6] (pesado para 6 GB y 7,5 GB de RAM) o legged_gym [4] | ★ | ✅✅ |
| 2 Algoritmo | **MAPPO por pata con crítico central y parámetros compartidos + identificador de pata** | MAPPO es estándar [1]; por pata ya mostró aprender más rápido y ser más robusto [2, 3] | PPO centralizado (grupo de comparación) | ★★ | ✅ (código MAPPO abierto [1]) |
| 2 Marchas | **Parámetros de marcha por fases** (frecuencia + desfase por pata), al estilo "Walk These Ways" + recompensa periódica | Una política, muchas marchas, transiciones suaves [12, 13] | Osciladores CPG-RL [14] (comparación) | ★★ | ✅✅ [12] con código |
| 2 Impedancia | **Rigidez como acción, por pata** (más amortiguamiento crítico) | Mejora seguimiento y recuperación ante empujones [19]; casi sin trabajos en multiagente | Rigidez fija (grupo de comparación) | ★★★ (combinada con multiagente) | ✅ |
| 2 Robustez | **Actor-crítico asimétrico** + aleatorización de dominio + empujones + **CaT** para restricciones | Simple y eficaz [10]; CaT reduce el ajuste de la recompensa [20] | RMA [9] | ★ | ✅✅ |
| 2 Simetría | **Aumento de datos por simetría** izquierda-derecha | Mejor marcha y más robustez [21, 22] | Red equivariante [22] | ★ | ✅ |
| 2 Teclado | **Comandos suavizados** (filtro de primer orden) + rangos de velocidad por marcha **validados con Froude** | Rangos con base física [16] | — | ★ | ✅✅ |
| 3 Percepción | **Maestro (alturas perfectas) → alumno (rayos de profundidad) con DAgger** | Técnica dominante [7, 8] | Profundidad de extremo a extremo [26] (demasiado costoso) | ★ | ✅ |
| 3 Habilidades | **Expertos por terreno → destilación → ajuste fino con RL** | Estado del arte 2025 [24, 25] | Una política desde cero (comparación) | ★★ | ✅ |
| 4 Cuerpos | **Agente de pata compartido entre 4, 6 y 8 patas** (la misma red de pata, con identificador y vecinas) | **No se encontró publicado** con MAPPO e impedancia | Una red por robot | ★★★ | ✅ |
| 5 Navegación | **Jerarquía:** política de navegación (PPO) que emite comandos + **cálculo geométrico de holgura** (¿cabe y a qué ángulo?) + **alcanzar-evitar** para seguridad | Jerarquía [23, 28]; seguridad [27] | De extremo a extremo (comparación, experimento E5) | ★★ | ✅ [27] con código |
| 6 Equipo | **MAPPO entre robots** (entrenamiento centralizado, ejecución descentralizada) + coordinador **A* + algoritmo húngaro** | Ya probado en equipos de cuadrúpedos (complementarias) | Coordinador aprendido | ★★ (con cuerpos distintos) | ✅ |

**Técnicas muy nuevas que dejaría como "trabajo futuro"** (difusión, transformers, modelos del mundo):

- **Por qué no ahora:**
  - son preprints recientes, sin código estable;
  - necesitan mucha GPU;
  - harían el trabajo difícil de reproducir.
- **Cómo usarlas:** se pueden mencionar en la discusión, o probarse en una sola fase como comparación (por ejemplo, un
  transformer en el nivel de navegación) si sobra tiempo.

---

## 5. ¿Qué tan publicable sería? (evaluación honesta)

**Lo que ya existe** (no es novedad por sí solo):
- MAPPO por pata [2, 3];
- impedancia aprendida [19];
- marchas parametrizadas [12];
- maestro → alumno [7, 8];
- navegación jerárquica [23, 28];
- equipos de cuadrúpedos (complementarias).

**Dónde está el aporte** (no se encontró publicado en esta búsqueda):
1. **Impedancia variable aprendida dentro de un esquema multiagente por pata:** cada pata decide su propia rigidez.
2. **Un mismo agente de pata que sirve para cuerpos de 4, 6 y 8 patas.** La política de pata no depende de la forma
   del cuerpo; es el aporte más fuerte y el más fácil de defender con experimentos.
3. **Equipo heterogéneo** (robots con distinto número de patas) **con una interfaz de comando común**, coordinado por
   MAPPO entre robots.
4. **Comparación sistemática y reproducible** entre multiagente y centralizado, entre impedancia fija y aprendida, y
   entre jerárquico y de extremo a extremo, todo en código abierto con MuJoCo, entrenable en una GPU de 6 GB.

**Estrategia de publicación** (de menor a mayor esfuerzo):
- **Artículo 1** (fases 0–2, más corto y seguro): *Locomoción multiagente por pata con impedancia variable aprendida y
  transiciones de marcha*.
  - Experimentos: E1 (por pata frente a centralizado), E3 (rigidez fija frente a aprendida) y E4 (marchas).
  - Destino: congreso regional o IEEE LARS/LACAR, o una revista como Robotics (MDPI).
- **Artículo 2** (fases 3–4): *Un agente de pata independiente del cuerpo para robots de 4, 6 y 8 patas*.
  - Es el de mayor novedad.
  - Destino: IEEE RA-L o un congreso como ICRA o IROS, si los resultados son fuertes.
- **Artículo 3** (fases 5–6): *Navegación jerárquica y coordinación de un equipo heterogéneo de robots con patas*.

**Riesgos para la publicación:**
- **Solo simulación.** Muchos congresos fuertes piden robot real. Hay que compensarlo con experimentos muy completos
  (≥ 3 semillas, experimentos comparativos, código abierto) y con validación física (Froude, energía por distancia).
- **Puede aparecer trabajo parecido.** Antes de escribir cada artículo hay que repetir esta búsqueda.

---

## 6. Requisitos de reproducibilidad (para no perder peso publicable)

- Código abierto y versiones fijadas: MuJoCo, PyTorch y la semilla de cada corrida.
- Los modelos MJCF de los 3 robots publicados.
- ≥ 3 semillas en todo, con media ± desviación e intervalos de confianza.
- Mapas y terrenos de evaluación fijos, separados del entrenamiento.
- Métricas estándar:
  - éxito y caídas;
  - error de seguimiento de velocidad;
  - **costo de transporte** (energía por distancia);
  - recuperación ante empujones normalizados;
  - Froude por marcha;
  - tiempo de convergencia.
- Un script que reproduzca cada figura.
