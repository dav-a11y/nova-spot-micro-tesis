#!/usr/bin/env bash
# Comparación de redes candidatas: entrena cada (semilla, red) y evalúa la última y la mejor política.
# Recorre por semilla (todas las redes con la semilla 1, luego la 2, …) para tener resultados comparables pronto.
# Uso: cola_redes.sh <minutos> <procesos> <entornos> "<redes>" <semilla>...
# Ej.: nohup setsid 12_Proyecto_Multiagente/codigo/mappo/cola_redes.sh 130 12 5 "A C D" 1 2 3 &
# Las corridas van a corridas/estable_<red>_s<semilla> (la red B ya está en estable_B_s1..3).
set -u
cd "$(dirname "$0")/../../.."                      # raíz del repositorio
PY=.venv-mujoco/bin/python
M=12_Proyecto_Multiagente/codigo/mappo
minutos=$1; procesos=$2; entornos=$3; redes=$4; shift 4
for s in "$@"; do
  for r in $redes; do
    D=12_Proyecto_Multiagente/corridas/estable_${r}_s$s
    if [ -f "$D/evaluacion_politica.txt" ]; then continue; fi      # ya hecha: no repetir
    rm -rf "$D"; mkdir -p "$D"                                     # una corrida cortada se descarta
    echo "$(date '+%F %T') red $r semilla $s: entrenando → $D" >> "$D/../cola.log"
    $PY $M/entrenar.py --salida "$D" --modo residuo --candidata "$r" --semilla "$s" --minutos "$minutos" \
        --procesos "$procesos" --entornos "$entornos" > "$D/salida.log" 2>&1
    for p in politica politica_mejor; do
      [ -f "$D/$p.pt" ] && $PY $M/evaluar.py --politica "$D/$p.pt" --episodios 5 > "$D/evaluacion_$p.txt" 2>&1
    done
    echo "$(date '+%F %T') red $r semilla $s: terminada" >> "$D/../cola.log"
  done
done
