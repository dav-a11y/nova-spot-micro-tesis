#!/usr/bin/env bash
# Verifica que los archivos son exactamente los del 6-nov-2026 y repite en simulación la viabilidad del pace v34.
# Uso (desde cualquier carpeta, con el entorno de requirements.txt activo o PY=<python> exportado):
#   06_Aprendizaje_PPO/entrenamiento_real_20261016/politica_pace_20261106/verificar.sh [--rapido]
set -e
AQUI="$(cd "$(dirname "$0")" && pwd)"
RAIZ="$(cd "$AQUI/../../.." && pwd)"
PY="${PY:-python3}"
# Ruta relativa de PY (p. ej. .venv-mujoco/bin/python) respecto a la carpeta desde la que se llama.
[[ "$PY" == */* ]] && PY="$(cd "$(dirname "$PY")" && pwd)/$(basename "$PY")"
cd "$RAIZ"
echo "== Sumas de comprobación"
# Las políticas (policy.zip y metadata.json) deben coincidir byte a byte. El código y el firmware de la lista
# cambiaron después (panel web del 30-nov y rutas de la reorganización del 15-dic): solo se avisa.
grep -E '\.(zip|json)$' "$AQUI/SHA256SUMS" | sha256sum -c
grep -vE '\.(zip|json)$' "$AQUI/SHA256SUMS" | sha256sum -c --quiet 2>/dev/null \
    || echo "Aviso: hay código modificado después de elegir las políticas (ver el README); las políticas sí coinciden."
EP=60; [ "${1:-}" = "--rapido" ] && EP=4
cd 06_Aprendizaje_PPO/entrenamiento_real_20261016
echo "== Viabilidad en simulación ($EP episodios, semillas 1001+); con 60 debe salir 100 %"
"$PY" -I evaluar_viabilidad.py --politica ppo_v10_robot/ppo_v34_pace_semilla_9517_1600k/policy.zip \
  --actuador actuadores_trote_articulacion.json --episodios $EP
