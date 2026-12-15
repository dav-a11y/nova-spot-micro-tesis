# Diapositivas de la sustentación (8 y 9 de diciembre de 2026)

Scripts que generan las diapositivas editables (.pptx de una diapositiva) y sus PNG.
Se basan en la plantilla `Tesis_Presentacion_davidv.3.pptx` y necesitan `python-pptx`
(en un venv aparte). `conclusiones_pdf.py` usa `reportlab`.
Los .pptx/.png generados no se suben (se regeneran con estos scripts).

| Script | Diapositiva |
|---|---|
| `diapo_recompensa_pptx.py`, `diapo_recompensa.py` | Ecuación de recompensa del PPO (verificada contra `entrenar_ppo_real.py`) |
| `diapo_arquitectura_pptx.py` | Arquitectura del aprendizaje: sim-to-real, entrenamiento, robot |
| `diapo_flujo4_pptx.py` | Flujo del aprendizaje (versión final) |
| `diapo_servo_pptx.py` | Modelo del servo dentro del simulador |
| `diapo_servo_real_pptx.py` | Cómo se midió el servo real y cómo se usa en `ejecutar_politica_robot.py` |
| `diapo_firmware_pptx.py` | Flujo del firmware Arduino (entrada/salida con protecciones) |
| `diapo_limitaciones_pptx.py` | Limitaciones y trabajo futuro |
| `diapo_entregables_pptx.py` | Entregables |
| `diapo_conclusiones_pptx.py {conclusiones\|comparacion}` | Conclusiones por objetivo y PPO frente al control |
| `presentacion_conclusiones_pptx.py` | Presentación de 4 diapositivas con conclusiones y PPO (versión vigente) |
| `conclusiones_pdf.py` | Versión PDF de las conclusiones |
| `qr/hacer_qr.py`, `qr/diapo_qr_pptx.py` | QR del repositorio y del video de YouTube |

Las rutas de salida apuntan a `~/Downloads`.
