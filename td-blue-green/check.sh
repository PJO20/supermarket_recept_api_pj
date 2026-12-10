#!/usr/bin/env bash
# Contrôler le SHA et le ticket de la couleur demandée depuis le réseau Docker.
set -euo pipefail
cd "$(dirname "$0")"
source ./compose.sh
color="${1:?Indiquez blue ou green.}"
case "$color" in
  blue) total=80 ;;
  green) total=75 ;;
  *) echo "Couleur attendue : blue ou green." >&2; exit 2 ;;
esac
image="$("${compose[@]}" config --images "api-$color")"
case "${2:-direct}" in
  direct) url="http://api-$color:8000" ;;
  proxy) url="http://proxy" ;;
  *) echo "Chemin attendu : direct ou proxy." >&2; exit 2 ;;
esac
# L'API peut encore démarrer ; le rechargement du proxy est également asynchrone.
for attempt in {1..12}; do
  if "${compose[@]}" exec -T "api-$color" python - "$url" "${image##*:}" "$total" < verify.py; then
    exit 0
  fi
  sleep 1
done
echo "Le SHA et le ticket attendus pour $color n’ont pas été confirmés." >&2
exit 1
