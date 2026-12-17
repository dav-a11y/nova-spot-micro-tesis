#!/usr/bin/env bash
# Ablación de arquitecturas (16-dic-2026): 5 redes × 3 marchas (las que no llegaban al 100 % de viabilidad).
#   base 64 tanh-64 tanh (referencia) · a1 128 tanh-64 tanh-32 tanh · a3 64 relu-64 relu
#   a4 128 relu-64 tanh · a5 128 relu-64 relu-32 tanh            (arquitecturas.py)
# Todo igual a la campaña v33 (desde cero, modelo de servos ajustado por marcha, semilla 9900, 3 M de pasos;
# galope 5 M); solo cambia la red. Luego viabilidad de todas las copias (20 episodios, semillas 1001-1020, como
# en la tesis) y confirmación de la mejor copia de cada red con 60 episodios nuevos (semillas 1021-1080).
# Uso: ablacion_arquitecturas_20261216/cola_ablacion.sh   (desde cualquier carpeta; PARALELO=8 por defecto)
set -u
AQUI="$(cd "$(dirname "$0")" && pwd)"
cd "$AQUI/.."
PY=../../.venv-mujoco/bin/python
D=ablacion_arquitecturas_20261216
PARALELO=${PARALELO:-8}
C="--completo --aleatorizar --lr 1e-4 --target-kl 0.03 --n-steps 2048 --dt 0.03 \
--w-actitud 30 --w-giro 10 --w-giro-ciclo 5 --w-suavidad 0.3 --w-coxas 1.0 --registrar-perdidas --guardar-cada 100000"
declare -A ARGS=(
 [trote]="--marcha trote --ciclo-trote 1.0 --femur 12 --tibia 12 --apertura 5 --ciclos-episodio 12 --w-avance 10 --w-lateral 20"
 [carrera]="--marcha carrera --ciclo-trote 0.8 --femur 12 --tibia 12 --apertura 5 --ciclos-episodio 12 --w-avance 10 --w-lateral 20"
 [galope]="--marcha galope --ciclo-trote 0.8 --femur 18 --tibia 7 --apertura 5 --coxa 8 --ciclos-episodio 12 --w-avance 30 --w-lateral 30")
declare -A PASOS=([trote]=3000000 [carrera]=3000000 [galope]=5000000)
SEMILLA=9900

trabajos=()
for m in galope trote carrera; do               # el galope primero: es el más largo
  for q in base a1 a3 a4 a5; do
    [ -f $D/${m}_$q/semilla_$SEMILLA/policy.zip ] && continue   # ya entrenada (para poder relanzar la cola)
    trabajos+=("OMP_NUM_THREADS=1 nice -n 5 $PY -I entrenar_ppo_real.py $C ${ARGS[$m]} \
--actuador actuadores_${m}_articulacion.json --arquitectura $q --seed $SEMILLA --timesteps ${PASOS[$m]} \
--output $D/${m}_$q > $D/log_${m}_$q.txt 2>&1")
  done
done
echo "$(date '+%F %T') entrenando ${#trabajos[@]} redes, $PARALELO a la vez" >> $D/cola.log
printf '%s\0' "${trabajos[@]}" | xargs -0 -P "$PARALELO" -I{} bash -c '{}'
faltan=0
for m in galope trote carrera; do for q in base a1 a3 a4 a5; do
  [ -f $D/${m}_$q/semilla_$SEMILLA/policy.zip ] || { echo "FALLÓ ${m}_$q (ver $D/log_${m}_$q.txt)" >> $D/cola.log; faltan=1; }
done; done
[ $faltan = 0 ] || exit 1
echo "$(date '+%F %T') ENTRENADO" >> $D/cola.log

for m in galope trote carrera; do
  for q in base a1 a3 a4 a5; do
    [ -f $D/viabilidad_${m}_$q.csv ] && continue   # ya evaluada (para poder relanzar la cola)
    P=""; for f in $D/${m}_$q/semilla_$SEMILLA/intermedias/policy_*_steps.zip $D/${m}_$q/semilla_$SEMILLA/policy.zip; do
      [ -f "$f" ] && P="$P --politica $f"; done
    OMP_NUM_THREADS=1 $PY -I evaluar_viabilidad.py $P --actuador actuadores_${m}_articulacion.json --procesos $PARALELO \
      --salida $D/viabilidad_${m}_$q.csv > $D/viabilidad_${m}_$q.txt 2>&1
  done
done
echo "$(date '+%F %T') VIABILIDAD" >> $D/cola.log

# Confirmación: la mejor copia de cada red (más viable; a igualdad, la más avanzada) con 60 episodios nuevos.
for m in galope trote carrera; do
  for q in base a1 a3 a4 a5; do
    [ -f $D/confirmacion_${m}_$q.csv ] && continue
    mejor=$($PY -c "
import csv,re
f=list(csv.DictReader(open('$D/viabilidad_${m}_$q.csv')))
paso=lambda r:int(re.search(r'policy_(\d+)_steps',r['copia']).group(1)) if 'steps' in r['copia'] else 10**9
print(max(f,key=lambda r:(float(r['viabilidad']),paso(r)))['copia'])")
    OMP_NUM_THREADS=1 $PY -I evaluar_viabilidad.py --politica $mejor --actuador actuadores_${m}_articulacion.json \
      --episodios 60 --semilla-inicial 1021 --procesos $PARALELO --salida $D/confirmacion_${m}_$q.csv > $D/confirmacion_${m}_$q.txt 2>&1
  done
done
# Las políticas de la tesis, con los mismos 60 episodios nuevos, como referencia.
for p in galope_semilla_9407_475k trote_semilla_9209_650k carrera_semilla_9301_500k; do
  m=${p%%_*}
  [ -f $D/confirmacion_${m}_tesis.csv ] && continue
  OMP_NUM_THREADS=1 $PY -I evaluar_viabilidad.py --politica ppo_v10_robot/ppo_v32_$p/policy.zip --actuador actuadores_${m}_articulacion.json \
    --episodios 60 --semilla-inicial 1021 --procesos $PARALELO --salida $D/confirmacion_${m}_tesis.csv > $D/confirmacion_${m}_tesis.txt 2>&1
done
echo "$(date '+%F %T') FIN" >> $D/cola.log
