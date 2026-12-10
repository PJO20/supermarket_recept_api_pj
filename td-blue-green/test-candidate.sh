#!/usr/bin/env bash
# Lancer les tests E2E écrits au TD 3 contre la couleur demandée par la PR.
set -euo pipefail
cd "$(dirname "$0")"
source ./compose.sh
color="$(tr -d "\r" < active-color.txt)"
case "$color" in
  blue) EXPECTED_TOTAL_CENTS=80 ;;
  green) EXPECTED_TOTAL_CENTS=75 ;;
  *) echo "active-color.txt doit contenir blue ou green." >&2; exit 2 ;;
esac
address="$("${compose[@]}" port "api-$color" 8000)"
if ! [[ "$address" =~ ^127\.0\.0\.1:[1-9][0-9]{0,4}$ ]]; then
  echo "Le candidat api-$color doit publier son port 8000 sur 127.0.0.1. Rejouez la step prepare." >&2
  exit 1
fi
BASE_URL="http://$address"
export BASE_URL EXPECTED_TOTAL_CENTS
echo "Test du candidat $color sur $BASE_URL. Ticket attendu : $EXPECTED_TOTAL_CENTS centimes."
cd ..
exec uv run --locked pytest tests/e2e -v
