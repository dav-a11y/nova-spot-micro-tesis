# Bitácora del proyecto multiagente

Registro con fecha de lo hecho y del **siguiente paso exacto**, para retomar sin perder el hilo (al apagar el PC o
empezar otra conversación). Lo más reciente va arriba.

---

## ▶ SIGUIENTE PASO
**Fase 1, hito H1: control por teclado con las marchas nominales.**
1. `codigo/marchas/marchas_nominales.py`: generar los ángulos de gateo, trote y galope para las 12 articulaciones
   (coxas incluidas), a partir de los parámetros por fases de `codigo/comandos/interfaz_comando.py` (frecuencia,
   desfases, apoyo, altura del paso), con avance, retroceso y giro según el comando.
2. `codigo/teclado/simulacion_teclado.py`: ventana de MuJoCo que lee G/T/W y las flechas
   (`comandos/teclado.py`) → `GestorComandos` → marcha nominal → `robots/nova12.py`. Si el visor de MuJoCo se
   cuelga, usar una ventana aparte para el teclado.
3. Probar los cambios de marcha sin reiniciar y grabar un video de 1 minuto → hito H1.

Después: `codigo/entornos/` (entorno multiagente con la recompensa de `docs/05_recompensa.md`) y
`codigo/mappo/` (MAPPO en PyTorch).

---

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
