# Charger dans Bash depuis le dossier td-blue-green. Les versions viennent du fichier Git.
unset IMAGE_REPOSITORY BLUE_SHA GREEN_SHA
export MSYS_NO_PATHCONV=1  # Git Bash doit conserver les chemins Linux dans le conteneur.
compose=(docker compose --env-file images.env -f compose.yaml -p supermarket-blue-green)
