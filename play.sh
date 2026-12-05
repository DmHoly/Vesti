#!/usr/bin/env bash
# Lance Vesti dans le navigateur. Crée l'environnement virtuel au premier lancement.
# Usage : ./play.sh [--seed N] [--port P] [--no-open]
set -euo pipefail
cd "$(dirname "$0")"

OPEN="--open"
ARGS=()
for a in "$@"; do
  if [ "$a" = "--no-open" ]; then OPEN=""; else ARGS+=("$a"); fi
done

if [ ! -d .venv ]; then
  echo "Première installation..."
  python3 -m venv .venv
  .venv/bin/pip install -q --upgrade pip
  .venv/bin/pip install -q -e . 2>/dev/null || .venv/bin/pip install -e .
fi

exec .venv/bin/python -m vesti serve $OPEN "${ARGS[@]+"${ARGS[@]}"}"
