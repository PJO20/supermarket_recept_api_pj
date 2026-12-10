#!/usr/bin/env bash
# Nettoyer uniquement les trois services du projet Compose blue-green.
set -euo pipefail
cd "$(dirname "$0")"
source ./compose.sh
"${compose[@]}" down
