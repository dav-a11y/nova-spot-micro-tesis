#!/usr/bin/env bash
# Repetición corregida de la ablación (17-dic-2026), tras revisar los ceros de la primera vuelta:
#  1. Trote y galope: 2 semillas más por red (9901 y 9902), igual que la semilla 9900 → 3 semillas por red.
#  2. Carrera en DOS ETAPAS, como se entrenó la de la tesis (v24 → v32): con el modelo de servos ajustado ni la
#     marcha nominal se sostiene (cae en 10 de 11 episodios), así que desde cero no hay nada que aprender.
#     Etapa 1: desde cero, 3 M de pasos con actuadores_ciclo2.json (como la v24).
#     Etapa 2: continúa 500 000 pasos con actuadores_carrera_articulacion.json (como la v32).
#     Semillas 9900, 9901 y 9902.
# Luego viabilidad de cada copia (20 episodios, 1001-1020) y confirmación de la mejor con 60 nuevos (1021-1080).
# Uso: ablacion_arquitecturas_20261216/cola_repeticion.sh   (PARALELO=11 por defecto; se puede relanzar)
set -u
AQUI="$(cd "$(dirname "$0")" && pwd)"
cd "$AQUI/.."
PY=../../.venv-mujoco/bin/python
D=ablacion_arquitecturas_20261216
PARALELO=${PARALELO:-11}
REDES="base a1 a3 a4 a5"
C="--completo --aleatorizar --lr 1e-4 --target-kl 0.03 --n-steps 2048 --dt 0.03 \
--w-actitud 30 --w-giro 10 --w-giro-ciclo 5 --w-suavidad 0.3 --w-coxas 1.0 --registrar-perdidas"
declare -A ARGS=(
 [trote]="--marcha trote --ciclo-trote 1.0 --femur 12 --tibia 12 --apertura 5 --ciclos-episodio 12 --w-avance 10 --w-lateral 20"
 [carrera]="--marcha carrera --ciclo-trote 0.8 --femur 12 --tibia 12 --apertura 5 --ciclos-episodio 12 --w-avance 10 --w-lateral 20"
 [galope]="--marcha galope --ciclo-trote 0.8 --femur 18 --tibia 7 --apertura 5 --coxa 8 --ciclos-episodio 12 --w-avance 30 --w-lateral 30")
ENT="OMP_NUM_THREADS=1 nice -n 5 $PY -I entrenar_ppo_real.py $C"

trabajos=()
for m in galope trote; do
  if [ $m = galope ]; then T=5000000; else T=3000000; fi
  for s in 9901 9902; do for q in $REDES; do
    [ -f $D/${m}_$q/semilla_$s/policy.zip ] && continue
    trabajos+=("$ENT ${ARGS[$m]} --actuador actuadores_${m}_articulacion.json --guardar-cada 100000 --arquitectura $q \
--seed $s --timesteps $T --output $D/${m}_$q > $D/log_${m}_${q}_$s.txt 2>&1")
  done; done
done
for s in 9900 9901 9902; do for q in $REDES; do
  [ -f $D/carrera2e_$q/semilla_$s/policy.zip ] && continue
  E1=$D/carrera2e_${q}_etapa1/semilla_$s/policy.zip
  trabajos+=("{ [ -f $E1 ] || $ENT ${ARGS[carrera]} --actuador actuadores_ciclo2.json --guardar-cada 100000 --arquitectura $q \
--seed $s --timesteps 3000000 --output $D/carrera2e_${q}_etapa1 > $D/log_carrera2e_${q}_etapa1_$s.txt 2>&1; } && \
$ENT ${ARGS[carrera]} --actuador actuadores_carrera_articulacion.json --guardar-cada 50000 --arquitectura $q \
--seed $s --timesteps 500000 --continuar $E1 --output $D/carrera2e_$q > $D/log_carrera2e_${q}_$s.txt 2>&1")
done; done
echo "$(date '+%F %T') repetición: ${#trabajos[@]} entrenamientos, $PARALELO a la vez" >> $D/cola.log
printf '%s\0' "${trabajos[@]}" | xargs -0 -P "$PARALELO" -I{} bash -c '{}'

faltan=0
for m in galope trote; do for s in 9901 9902; do for q in $REDES; do
  [ -f $D/${m}_$q/semilla_$s/policy.zip ] || { echo "FALLÓ ${m}_$q semilla $s" >> $D/cola.log; faltan=1; }
done; done; done
for s in 9900 9901 9902; do for q in $REDES; do
  [ -f $D/carrera2e_$q/semilla_$s/policy.zip ] || { echo "FALLÓ carrera2e_$q semilla $s" >> $D/cola.log; faltan=1; }
done; done
[ $faltan = 0 ] || exit 1
echo "$(date '+%F %T') REPETICIÓN ENTRENADA" >> $D/cola.log

evaluar() {  # evaluar <carpeta de la red> <semilla> <actuador> <nombre>
  local dir=$1 s=$2 act=$3 n=$4 P=""
  if [ ! -f $D/viabilidad_$n.csv ]; then
    for f in $D/$dir/semilla_$s/intermedias/policy_*_steps.zip $D/$dir/semilla_$s/policy.zip; do [ -f "$f" ] && P="$P --politica $f"; done
    OMP_NUM_THREADS=1 $PY -I evaluar_viabilidad.py $P --actuador $act --procesos $PARALELO \
      --salida $D/viabilidad_$n.csv > $D/viabilidad_$n.txt 2>&1
  fi
  [ -f $D/confirmacion_$n.csv ] && return
  local mejor=$($PY -c "
import csv,re
f=list(csv.DictReader(open('$D/viabilidad_$n.csv')))
paso=lambda r:int(re.search(r'policy_(\d+)_steps',r['copia']).group(1)) if 'steps' in r['copia'] else 10**9
print(max(f,key=lambda r:(float(r['viabilidad']),paso(r)))['copia'])")
  OMP_NUM_THREADS=1 $PY -I evaluar_viabilidad.py --politica $mejor --actuador $act --episodios 60 --semilla-inicial 1021 \
    --procesos $PARALELO --salida $D/confirmacion_$n.csv > $D/confirmacion_$n.txt 2>&1
}
for m in galope trote; do for s in 9901 9902; do for q in $REDES; do
  evaluar ${m}_$q $s actuadores_${m}_articulacion.json ${m}_${q}_$s
done; done; done
for s in 9900 9901 9902; do for q in $REDES; do
  evaluar carrera2e_$q $s actuadores_carrera_articulacion.json carrera2e_${q}_$s
done; done
echo "$(date '+%F %T') FIN REPETICIÓN" >> $D/cola.log
