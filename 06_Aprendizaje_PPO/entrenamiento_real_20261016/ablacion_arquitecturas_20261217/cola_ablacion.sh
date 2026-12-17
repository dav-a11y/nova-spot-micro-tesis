#!/usr/bin/env bash
# Ablación de arquitecturas, versión final (17-dic-2026). Reemplaza la del 16-dic, que tenía una sola semilla y
# entrenaba la carrera directamente con el modelo de servos ajustado (con él ni la marcha nominal se sostiene).
#
# 5 redes (arquitecturas.py) × 3 marchas × 3 semillas (9900, 9901, 9902) = 45 entrenamientos, todos desde cero,
# con la misma recompensa y configuración que la tesis (campañas v24, v32 y v33). Solo cambia la red.
#   trote:   3 M de pasos con actuadores_trote_articulacion.json
#   galope:  5 M de pasos con actuadores_galope_articulacion.json
#   carrera: en dos etapas, como la política de la tesis (v24 → v32):
#            etapa 1, 3 M de pasos con actuadores_ciclo2.json; etapa 2, continúa 500 000 con actuadores_carrera_articulacion.json
# Evaluación: viabilidad de cada copia (20 episodios, semillas 1001-1020), confirmación de la mejor copia de cada
# entrenamiento con 60 episodios nuevos (1021-1080), y las 3 políticas de la tesis con esos mismos 60 episodios.
# Uso: ablacion_arquitecturas_20261217/cola_ablacion.sh   (PARALELO=12 por defecto; se puede relanzar: salta lo hecho)
set -u
AQUI="$(cd "$(dirname "$0")" && pwd)"
cd "$AQUI/.."
PY=../../.venv-mujoco/bin/python
D=ablacion_arquitecturas_20261217
PARALELO=${PARALELO:-12}
REDES="base a1 a3 a4 a5"
SEMILLAS="9900 9901 9902"
C="--completo --aleatorizar --lr 1e-4 --target-kl 0.03 --n-steps 2048 --dt 0.03 \
--w-actitud 30 --w-giro 10 --w-giro-ciclo 5 --w-suavidad 0.3 --w-coxas 1.0 --registrar-perdidas"
declare -A ARGS=(
 [trote]="--marcha trote --ciclo-trote 1.0 --femur 12 --tibia 12 --apertura 5 --ciclos-episodio 12 --w-avance 10 --w-lateral 20"
 [carrera]="--marcha carrera --ciclo-trote 0.8 --femur 12 --tibia 12 --apertura 5 --ciclos-episodio 12 --w-avance 10 --w-lateral 20"
 [galope]="--marcha galope --ciclo-trote 0.8 --femur 18 --tibia 7 --apertura 5 --coxa 8 --ciclos-episodio 12 --w-avance 30 --w-lateral 30")
ENT="OMP_NUM_THREADS=1 $PY -I entrenar_ppo_real.py $C"

trabajos=()
for s in $SEMILLAS; do for q in $REDES; do      # el galope primero: es el más largo
  [ -f $D/galope_$q/semilla_$s/policy.zip ] || trabajos+=("$ENT ${ARGS[galope]} --actuador actuadores_galope_articulacion.json \
--guardar-cada 100000 --arquitectura $q --seed $s --timesteps 5000000 --output $D/galope_$q > $D/log_galope_${q}_$s.txt 2>&1")
done; done
for s in $SEMILLAS; do for q in $REDES; do
  E1=$D/carrera_etapa1_$q/semilla_$s/policy.zip
  [ -f $D/carrera_$q/semilla_$s/policy.zip ] || trabajos+=("{ [ -f $E1 ] || $ENT ${ARGS[carrera]} --actuador actuadores_ciclo2.json \
--guardar-cada 100000 --arquitectura $q --seed $s --timesteps 3000000 --output $D/carrera_etapa1_$q > $D/log_carrera_etapa1_${q}_$s.txt 2>&1; } && \
$ENT ${ARGS[carrera]} --actuador actuadores_carrera_articulacion.json --guardar-cada 50000 --arquitectura $q --seed $s \
--timesteps 500000 --continuar $E1 --output $D/carrera_$q > $D/log_carrera_${q}_$s.txt 2>&1")
done; done
for s in $SEMILLAS; do for q in $REDES; do
  [ -f $D/trote_$q/semilla_$s/policy.zip ] || trabajos+=("$ENT ${ARGS[trote]} --actuador actuadores_trote_articulacion.json \
--guardar-cada 100000 --arquitectura $q --seed $s --timesteps 3000000 --output $D/trote_$q > $D/log_trote_${q}_$s.txt 2>&1")
done; done
echo "$(date '+%F %T') entrenando ${#trabajos[@]} redes, $PARALELO a la vez" >> $D/cola.log
printf '%s\0' "${trabajos[@]}" | xargs -0 -P "$PARALELO" -I{} bash -c '{}'

faltan=0
for m in galope carrera trote; do for s in $SEMILLAS; do for q in $REDES; do
  [ -f $D/${m}_$q/semilla_$s/policy.zip ] || { echo "FALLÓ ${m}_$q semilla $s" >> $D/cola.log; faltan=1; }
done; done; done
[ $faltan = 0 ] || exit 1
echo "$(date '+%F %T') ENTRENADO" >> $D/cola.log

evaluar() {  # evaluar <marcha> <red> <semilla>
  local m=$1 q=$2 s=$3 n=$1_$2_$3 P="" act=actuadores_$1_articulacion.json
  if [ ! -f $D/viabilidad_$n.csv ]; then
    for f in $D/${m}_$q/semilla_$s/intermedias/policy_*_steps.zip $D/${m}_$q/semilla_$s/policy.zip; do [ -f "$f" ] && P="$P --politica $f"; done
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
  mkdir -p $D/${m}_$q/semilla_$s/mejor && cp $mejor $D/${m}_$q/semilla_$s/mejor/policy.zip && echo "$mejor" > $D/${m}_$q/semilla_$s/mejor/ORIGEN.txt
}
for m in galope carrera trote; do for s in $SEMILLAS; do for q in $REDES; do evaluar $m $q $s; done; done; done
for p in galope_semilla_9407_475k trote_semilla_9209_650k carrera_semilla_9301_500k; do
  m=${p%%_*}
  [ -f $D/confirmacion_${m}_tesis.csv ] && continue
  OMP_NUM_THREADS=1 $PY -I evaluar_viabilidad.py --politica ppo_v10_robot/ppo_v32_$p/policy.zip --actuador actuadores_${m}_articulacion.json \
    --episodios 60 --semilla-inicial 1021 --procesos $PARALELO --salida $D/confirmacion_${m}_tesis.csv > $D/confirmacion_${m}_tesis.txt 2>&1
done
echo "$(date '+%F %T') EVALUADO" >> $D/cola.log
$PY $D/analizar_ablacion.py > $D/analisis.txt 2>&1 && echo "$(date '+%F %T') FIN" >> $D/cola.log
