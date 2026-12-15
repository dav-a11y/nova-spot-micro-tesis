# 01 · Documentos

| Carpeta | Contenido |
|---|---|
| [`Tesis/`](Tesis/README.md) | **Informe final entregado:** [`Tesis_Nova_Spot_Micro.pdf`](Tesis/Tesis_Nova_Spot_Micro.pdf) (97 páginas, versión del 17-nov-2026). También su fuente LaTeX (`Thesis.tex`, `Chapters/`, `Figures/`), los scripts que generan las figuras (`generar_*.py`) y `compilar.sh`. |
| `Anteproyecto/` | Anteproyecto en LaTeX. |
| `Presentaciones/` | Sustentación del 6-nov (`Sustentacion_20261106/`, con los scripts de sus figuras), las diapositivas del 8 y 9 de diciembre (`diapositivas_sustentacion_20261208/`) y las presentaciones del 28 y 29 de octubre. |
| `Modelo_matematico/` | Cinemática de la marcha y modelo matemático en LaTeX, con los ejemplos numéricos (`generar_ejemplos_modelo.py`). |
| `Fuentes/` | Hojas de datos (servo MG996R-360). |

## Compilar la tesis

```bash
cd 01_Documentos/Tesis
./compilar.sh          # TeX Live con biber; genera Tesis_Nova_Spot_Micro.pdf
```

Las figuras se regeneran con los `generar_*.py` de la misma carpeta, a partir de los datos de las carpetas 04 a 07.
