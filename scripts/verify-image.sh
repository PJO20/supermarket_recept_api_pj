#!/usr/bin/env bash
# Vérifie une image de l’API contre une base PostgreSQL temporaire.
# Usage depuis la racine du dépôt : bash scripts/verify-image.sh IMAGE:TAG
set -euo pipefail

if [[ $# != 1 || -z "$1" ]]; then
  echo "Utilisation : bash scripts/verify-image.sh IMAGE:TAG" >&2
  exit 2
fi
if [[ ! -f db/init.sql ]]; then
  echo "db/init.sql est introuvable. Lancez le script à la racine du dépôt." >&2
  exit 2
fi

image="$1"
workdir=$(mktemp -d)
network="supermarket-ci-${workdir##*/}"
db=""
api=""
network_id=""

cleanup() {
  # Sans argument. Consigne les logs sur erreur, libère les ressources créées
  # pour cette exécution puis restitue le code de sortie de la vérification.
  result=$?
  set +e
  if [[ -n "$api" ]]; then
    if [[ $result != 0 ]]; then docker logs "$api" >&2; fi
    docker rm --force --volumes "$api" >/dev/null
  fi
  if [[ -n "$db" ]]; then
    if [[ $result != 0 ]]; then docker logs "$db" >&2; fi
    docker rm --force --volumes "$db" >/dev/null
  fi
  if [[ -n "$network_id" ]]; then docker network rm "$network_id" >/dev/null; fi
  rmdir "$workdir"
  exit "$result"
}
trap cleanup EXIT

network_id=$(docker network create "$network")
db=$(docker run --detach --network "$network" --network-alias db \
  --env POSTGRES_USER=supermarket --env POSTGRES_DB=supermarket \
  --env POSTGRES_PASSWORD=td-local \
  --mount "type=bind,src=$PWD/db/init.sql,dst=/docker-entrypoint-initdb.d/init.sql,readonly" \
  postgres:17)

for ((attempt=0; attempt<60; attempt++)); do
  if docker exec "$db" pg_isready -q -h 127.0.0.1 -U supermarket -d supermarket; then break; fi
  sleep 1
done
docker exec "$db" pg_isready -h 127.0.0.1 -U supermarket -d supermarket
docker exec "$db" psql -v ON_ERROR_STOP=1 -U supermarket -d supermarket \
  -c "UPDATE products SET unit_price_cents = 110 WHERE product_id = 'milk'"

api=$(docker run --detach --network "$network" --publish 127.0.0.1::8000 \
  --env DATABASE_URL=postgresql://supermarket:td-local@db:5432/supermarket "$image")
address=$(docker port "$api" 8000/tcp)
curl --fail --silent --show-error --retry 15 --retry-all-errors --retry-delay 1 \
  --max-time 3 "http://$address/health" >/dev/null
python3 - "http://$address/catalog" <<'PYTHON'
import json
import sys
from urllib.request import urlopen

with urlopen(sys.argv[1], timeout=5) as response:
    products = json.load(response)["products"]

prices = [item["unit_price_cents"] for item in products if item["product_id"] == "milk"]
if prices != [110]:
    raise SystemExit(f"/catalog : prix du lait attendu [110] centimes, obtenu {prices}")
print("/catalog renvoie le prix de PostgreSQL : 110 centimes.")
PYTHON
