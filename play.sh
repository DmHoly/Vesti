#!/usr/bin/env bash
# Lance Vesti dans le navigateur. Crée l'environnement virtuel au premier lancement.
# Usage : ./play.sh [--seed N] [--port P] [--no-open] [--stop]
#   Ctrl+C arrête le serveur. --stop tue un serveur resté actif sur le port.
set -uo pipefail
cd "$(dirname "$0")"

OPEN="--open"; PORT=8000; STOP=0; ARGS=()
while [ $# -gt 0 ]; do
  case "$1" in
    --no-open) OPEN="" ;;
    --stop) STOP=1 ;;
    --port) PORT="$2"; ARGS+=("--port" "$2"); shift ;;
    *) ARGS+=("$1") ;;
  esac
  shift
done

pid_on_port() { ss -ltnpH "sport = :$PORT" 2>/dev/null | grep -o 'pid=[0-9]*' | head -1 | cut -d= -f2; }

if [ "$STOP" = 1 ]; then
  pid=$(pid_on_port)
  if [ -n "$pid" ]; then kill "$pid" && echo "Serveur (pid $pid) arrêté sur le port $PORT."; else echo "Rien n'écoute sur le port $PORT."; fi
  exit 0
fi

pid=$(pid_on_port)
if [ -n "$pid" ]; then
  echo "Le port $PORT est déjà utilisé (pid $pid)."
  read -r -p "Tuer ce processus et relancer ? [O/n] " rep
  case "${rep:-o}" in [nN]*) echo "Abandon."; exit 1 ;; esac
  kill "$pid"; sleep 1
fi

if [ ! -d .venv ]; then
  echo "Première installation..."
  python3 -m venv .venv
  .venv/bin/pip install -q --upgrade pip
  .venv/bin/pip install -q -e . 2>/dev/null || .venv/bin/pip install -e .
fi

echo "Vesti : http://127.0.0.1:$PORT/   (Ctrl+C pour arrêter, ou ./play.sh --stop)"
trap 'echo; echo "Arrêt du serveur..."' INT
.venv/bin/python -m vesti serve $OPEN "${ARGS[@]+"${ARGS[@]}"}"
code=$?
trap - INT
echo "Serveur arrêté (code $code)."
# garde la fenêtre ouverte si le script a été lancé par double-clic
if [ ! -t 1 ] || [ -n "${VESTI_PAUSE:-}" ] || [ "$code" -ne 0 ]; then read -r -p "Appuie sur Entrée pour fermer." _; fi
exit "$code"
