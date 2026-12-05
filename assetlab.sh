#!/usr/bin/env bash
# Lance l'atelier d'assets (génération d'images). Crée l'environnement au premier lancement.
# Usage : ./assetlab.sh [--mock] [--install-gpu] [--port P] [--no-open] [--stop]
#   --mock         test sans GPU (images factices, aucune installation lourde)
#   --install-gpu  installe PyTorch ROCm + diffusers (une fois, plusieurs Go)
#   --stop         arrête un atelier resté actif sur le port
# Variables : ROCM_INDEX (défaut rocm6.4), ASSETLAB_PORT
set -uo pipefail
cd "$(dirname "$0")"

PORT="${ASSETLAB_PORT:-8800}"; MOCK=0; GPU=0; STOP=0; OPEN=""
while [ $# -gt 0 ]; do
  case "$1" in
    --mock) MOCK=1 ;;
    --install-gpu) GPU=1 ;;
    --stop) STOP=1 ;;
    --no-open) OPEN="--no-open" ;;
    --port) PORT="$2"; shift ;;
    -h|--help) sed -n '2,8p' "$0"; exit 0 ;;
    *) echo "Option inconnue : $1"; exit 1 ;;
  esac
  shift
done

pid_on_port() { ss -ltnpH "sport = :$PORT" 2>/dev/null | grep -o 'pid=[0-9]*' | head -1 | cut -d= -f2; }

if [ "$STOP" = 1 ]; then
  P=$(pid_on_port)
  if [ -n "$P" ]; then kill "$P" && echo "Atelier arrêté (pid $P, port $PORT)."; else echo "Aucun atelier sur le port $PORT."; fi
  exit 0
fi

if [ -n "$(pid_on_port)" ]; then
  echo "Le port $PORT est déjà utilisé (pid $(pid_on_port)). Ouvre http://127.0.0.1:$PORT ou lance : ./assetlab.sh --stop"
  exit 1
fi

VENV=.venv-lab
if [ ! -d "$VENV" ]; then
  echo "Création de l'environnement $VENV…"
  python3 -m venv "$VENV" || { echo "Impossible de créer l'environnement (python3-venv installé ?)"; exit 1; }
  "$VENV/bin/pip" install -q --upgrade pip pillow || exit 1
fi
PY="$VENV/bin/python"

if [ "$GPU" = 1 ]; then
  IDX="${ROCM_INDEX:-rocm6.4}"
  echo "Installation de PyTorch ($IDX) et diffusers : plusieurs Go, patience…"
  "$VENV/bin/pip" install torch --index-url "https://download.pytorch.org/whl/$IDX" || { echo "Échec PyTorch. Essaie ROCM_INDEX=rocm7.0 ./assetlab.sh --install-gpu"; exit 1; }
  "$VENV/bin/pip" install diffusers transformers accelerate safetensors sentencepiece protobuf rembg onnxruntime || exit 1
  echo "Vérification du GPU :"
  "$PY" -c "import torch;print('GPU vu par PyTorch :', torch.cuda.is_available(), torch.cuda.get_device_name(0) if torch.cuda.is_available() else '')"
fi

if [ "$MOCK" = 0 ] && ! "$PY" -c "import torch, diffusers" 2>/dev/null; then
  echo "Le moteur de génération n'est pas installé."
  echo "  → ./assetlab.sh --install-gpu   (installe PyTorch ROCm + diffusers)"
  echo "  → ./assetlab.sh --mock          (tester l'interface sans GPU)"
  exit 1
fi

[ "$MOCK" = 1 ] && export ASSETLAB_PRESET=mock
export ASSETLAB_PORT="$PORT"
exec "$PY" tools/assetlab/app.py $OPEN
