#!/usr/bin/env bash
# Liste les serveurs Vesti qui tournent et permet de les arrêter.
#
#   ./servers.sh            liste, puis propose d'en arrêter (en terminal interactif)
#   ./servers.sh list       liste seulement
#   ./servers.sh kill N     arrête le serveur n° N de la liste (ou son PID)
#   ./servers.sh kill all   arrête tous les serveurs
set -u

# serveurs lancés par `python -m vesti serve` (play.sh, à la main ou en arrière-plan)
find_servers() {
  ps -eo pid=,args= | awk '$0 ~ /-m vesti serve/ && $0 !~ /awk/ { print }'
}

port_of() {
  local args="$1" port
  port=$(sed -n 's/.*--port[ =]\([0-9]\{1,5\}\).*/\1/p' <<<"$args")
  echo "${port:-8000}"
}

show() {
  PIDS=(); PORTS=()
  local n=0 line pid args
  while IFS= read -r line; do
    [ -z "$line" ] && continue
    pid=$(awk '{print $1}' <<<"$line")
    args=$(sed 's/^ *[0-9]* *//' <<<"$line")
    n=$((n + 1))
    PIDS+=("$pid"); PORTS+=("$(port_of "$args")")
    printf '  %d)  pid %-7s port %-5s http://127.0.0.1:%s/\n' "$n" "$pid" "${PORTS[$((n - 1))]}" "${PORTS[$((n - 1))]}"
  done < <(find_servers)
  if [ "$n" -eq 0 ]; then
    echo "Aucun serveur Vesti ne tourne."
  else
    echo
    echo "$n serveur(s) Vesti en cours."
  fi
}

stop_pid() {
  local pid="$1"
  if kill "$pid" 2>/dev/null; then
    for _ in 1 2 3 4 5 6 7 8 9 10; do kill -0 "$pid" 2>/dev/null || { echo "  arrêté : pid $pid"; return; }; sleep 0.2; done
    kill -9 "$pid" 2>/dev/null && echo "  tué (SIGKILL) : pid $pid"
  else
    echo "  pid $pid : déjà arrêté ou inaccessible"
  fi
}

kill_target() {
  local t="$1"
  if [ "$t" = "all" ] || [ "$t" = "tous" ]; then
    [ "${#PIDS[@]}" -eq 0 ] && { echo "Rien à arrêter."; return; }
    for p in "${PIDS[@]}"; do stop_pid "$p"; done
  elif [[ "$t" =~ ^[0-9]+$ ]] && [ "$t" -ge 1 ] && [ "$t" -le "${#PIDS[@]}" ]; then
    stop_pid "${PIDS[$((t - 1))]}"
  elif [[ "$t" =~ ^[0-9]+$ ]] && printf '%s\n' "${PIDS[@]:-}" | grep -qx "$t"; then
    stop_pid "$t"
  else
    echo "Cible inconnue : $t (numéro de la liste, PID, ou « all »)"
    return 1
  fi
}

cmd="${1:-}"
case "$cmd" in
  list|ls)
    show ;;
  kill|stop)
    show
    [ $# -lt 2 ] && { echo "Usage : $0 kill <n°|pid|all>"; exit 1; }
    echo
    kill_target "$2" ;;
  "")
    show
    if [ "${#PIDS[@]}" -gt 0 ] && [ -t 0 ]; then
      echo
      read -r -p "Arrêter lesquels ? (numéro, « all », ou Entrée pour ne rien faire) : " ans
      [ -n "$ans" ] && { echo; for a in $ans; do kill_target "$a"; done; }
    fi ;;
  *)
    echo "Usage : $0 [list | kill <n°|pid|all>]"; exit 1 ;;
esac
