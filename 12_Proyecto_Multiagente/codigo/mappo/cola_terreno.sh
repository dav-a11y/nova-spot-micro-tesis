#!/usr/bin/env bash
# Entrenamiento en terreno irregular (31-dic-2026): parte de la red B entrenada en plano y sigue entrenando con un
# relieve nuevo en cada episodio (desnivel al azar entre 0 y <desnivel> m). Evalúa en plano y con 2, 4 y 6 cm.
# No empieza una corrida si no alcanza a terminar antes de <hora límite> (HH:MM; "" = sin límite).
# Uso: cola_terreno.sh <minutos> <desnivel> <inicial.pt> "<hora límite>" <semilla>...
# Ej.: nohup setsid 12_Proyecto_Multiagente/codigo/mappo/cola_terreno.sh 130 0.06 \
#        12_Proyecto_Multiagente/corridas/estable_B_s3/politica.pt "19:00" 1 2 3 &
set -u
cd "$(dirname "$0")/../../.."
PY=.venv-mujoco/bin/python
M=12_Proyecto_Multiagente/codigo/mappo
minutos=$1; desnivel=$2; inicial=$3; limite=$4; shift 4
for s in "$@"; do
  D=12_Proyecto_Multiagente/corridas/terreno_B_s$s
  if [ -f "$D/evaluacion_6cm.txt" ]; then continue; fi
  if [ -n "$limite" ] && [ $(( $(date +%s) + (${minutos%.*} + 6) * 60 )) -gt $(date -d "$limite" +%s) ]; then
    echo "$(date '+%F %T') terreno semilla $s: no alcanza antes de las $limite; se deja para después" >> 12_Proyecto_Multiagente/corridas/cola.log; break
  fi
  rm -rf "$D"; mkdir -p "$D"
  echo "$(date '+%F %T') terreno semilla $s: entrenando → $D" >> "$D/../cola.log"
  $PY $M/entrenar.py --salida "$D" --modo residuo --candidata B --semilla "$s" --minutos "$minutos" \
      --terreno "$desnivel" --continuar "$inicial" --std-inicial 0.2 --procesos 12 --entornos 5 > "$D/salida.log" 2>&1
  for h in 0 0.02 0.04 0.06; do
    $PY $M/evaluar.py --politica "$D/politica.pt" --episodios 10 --terreno $h > "$D/evaluacion_$(python3 -c "print(round($h*100))")cm.txt" 2>&1 &
  done; wait
  echo "$(date '+%F %T') terreno semilla $s: terminada" >> "$D/../cola.log"
done
