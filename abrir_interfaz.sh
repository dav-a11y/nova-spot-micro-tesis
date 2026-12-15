#!/usr/bin/env bash
# Abre la interfaz gráfica (panel web) del Nova Spot Micro con un solo comando:
#   ./abrir_interfaz.sh                  # Arduino en /dev/ttyACM0 (si no está, funciona en modo Simulado)
#   ./abrir_interfaz.sh --serie /dev/ttyACM1
# Arranca el servidor con el entorno .venv-mujoco y abre el navegador en http://localhost:8080.
# Si el panel ya está corriendo, solo abre el navegador. Ctrl+C lo cierra.
set -euo pipefail
RAIZ="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
PUERTO="${PUERTO:-8080}"
PY="$RAIZ/.venv-mujoco/bin/python"
URL="http://localhost:$PUERTO"

abrir_navegador() {
  [ -n "${SIN_NAVEGADOR:-}" ] && return 0
  if command -v xdg-open >/dev/null; then xdg-open "$URL" >/dev/null 2>&1 &
  else echo "Abre en el navegador: $URL"; fi
}

if curl -s -o /dev/null "$URL/api/estado" 2>/dev/null; then
  echo "El panel ya está corriendo en $URL; abriendo el navegador."
  abrir_navegador
  exit 0
fi

if [ ! -x "$PY" ]; then
  echo "Falta el entorno .venv-mujoco. Créalo una vez con (ver README.md, paso 2):"
  echo "  python3.10 -m venv .venv-mujoco"
  echo "  .venv-mujoco/bin/pip install -r 06_Aprendizaje_PPO/entrenamiento_real_20261016/politicas_elegidas_20261105/requirements.txt"
  exit 1
fi

cd "$RAIZ"
"$PY" -u 08_Interfaz_grafica/panel_web/servidor_panel.py --puerto "$PUERTO" "$@" &
SERVIDOR=$!
trap 'kill $SERVIDOR 2>/dev/null' EXIT INT TERM
for _ in $(seq 1 40); do
  curl -s -o /dev/null "$URL/api/estado" 2>/dev/null && break
  kill -0 $SERVIDOR 2>/dev/null || { echo "El servidor no arrancó (mira el error arriba)."; exit 1; }
  sleep 0.25
done
abrir_navegador
echo "Interfaz abierta en $URL. Ctrl+C para cerrarla."
wait $SERVIDOR
