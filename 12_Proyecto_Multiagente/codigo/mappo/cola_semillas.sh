#!/usr/bin/env bash
# Entrena varias semillas seguidas y evalúa cada una (última y mejor política).
# Uso: cola_semillas.sh <prefijo> <minutos> <procesos> <entornos> <semilla>...
# Ej.: nohup setsid 12_Proyecto_Multiagente/codigo/mappo/cola_semillas.sh estable_B 130 12 4 1 2 3 &
set -u
cd "$(dirname "$0")/../../.."                      # raíz del repositorio
PY=.venv-mujoco/bin/python
M=12_Proyecto_Multiagente/codigo/mappo
prefijo=$1; minutos=$2; procesos=$3; entornos=$4; shift 4
for s in "$@"; do
  D=12_Proyecto_Multiagente/corridas/${prefijo}_s$s
  mkdir -p "$D"
  echo "$(date '+%F %T') semilla $s: entrenando → $D" >> "$D/../cola.log"
  $PY $M/entrenar.py --salida "$D" --modo residuo --candidata B --semilla "$s" --minutos "$minutos" \
      --procesos "$procesos" --entornos "$entornos" > "$D/salida.log" 2>&1
  for p in politica politica_mejor; do
    [ -f "$D/$p.pt" ] && $PY $M/evaluar.py --politica "$D/$p.pt" --episodios 5 > "$D/evaluacion_$p.txt" 2>&1
  done
  echo "$(date '+%F %T') semilla $s: terminada" >> "$D/../cola.log"
done
