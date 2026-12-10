#!/usr/bin/env bash
# Déployer les deux versions puis diriger le proxy vers celle validée par le test.
set -euo pipefail
cd "$(dirname "$0")"
source ./compose.sh
# Au TD 2, l’appel sans argument enchaîne les deux phases.
if [[ $# -eq 0 ]]; then
  bash ./deploy.sh prepare
  bash ./deploy.sh promote
  exit 0
fi
if [[ $# -ne 1 || ( "$1" != "prepare" && "$1" != "promote" ) ]]; then
  echo "Usage : bash td-blue-green/deploy.sh [prepare|promote]" >&2
  exit 2
fi
color="$(tr -d "\r" < active-color.txt)"
case "$color" in
  blue|green) ;;
  *) echo "active-color.txt doit contenir blue ou green." >&2; exit 2 ;;
esac
blue="$("${compose[@]}" config --images api-blue)"
green="$("${compose[@]}" config --images api-green)"
for image in "$blue" "$green"; do
  if ! [[ "$image" =~ ^ghcr\.io/[a-z0-9._-]+/[a-z0-9._-]+:[0-9a-f]{40}$ ]]; then
    echo "images.env : indiquez un dépôt GHCR et les SHA complets (40 caractères) des images publiées." >&2
    exit 2
  fi
done
if [[ "$blue" == "$green" ]]; then
  echo "images.env : BLUE_SHA et GREEN_SHA doivent désigner deux images différentes." >&2
  exit 2
fi
if [[ "$1" == "prepare" ]]; then
  "${compose[@]}" pull api-blue api-green
  "${compose[@]}" up --detach --wait --wait-timeout 90 api-blue api-green
  exit 0
fi
# Contrôle livré au TD 2 : la cible doit répondre avec le bon SHA et le bon ticket.
bash check.sh "$color"

# Garder le proxy et sa route actuelle pendant toute la validation de la nouvelle route.
"${compose[@]}" up --detach --no-recreate proxy
sed "s/@COLOR@/$color/g" nginx.conf.template | "${compose[@]}" exec -T proxy sh -c 'cat > /tmp/td-nginx.next'
"${compose[@]}" exec -T proxy nginx -t -c /tmp/td-nginx.next
"${compose[@]}" exec -T proxy sh -ec 'mv /tmp/td-nginx.next /tmp/td-nginx.conf; nginx -c /tmp/td-nginx.conf -s reload'
bash check.sh "$color" proxy
