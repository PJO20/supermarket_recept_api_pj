# J4 · Déploiement blue-green et tests E2E

Vous allez faire passer les requêtes de Blue à Green sur une adresse stable, `http://127.0.0.1:8081`. Nginx envoie le trafic à la couleur active. Les deux API lisent le catalogue de la même base. L’API du projet principal continue de répondre sur le port **8000**.

Placez le dossier `td-blue-green/` à la racine de votre dépôt privé. Gardez la stack Compose du TD 1 et le runner en marche. Le port 8081 doit être libre. Sous Windows, utilisez Git Bash et les conteneurs Linux de Docker Desktop.

## TD 2 · Basculer le trafic

1. **PR métier.** Notez le SHA déjà livré sur main au TD 1 et vérifiez qu’il existe dans GHCR. Cette image sert de version Blue, avec la remise de 20 % sur les pommes. Créez une PR qui porte cette remise à 25 % et adapte les tests concernés. Mergez-la, puis relevez le SHA publié sur main dans le run qui suit le merge. Cette deuxième image sera Green.
2. **PR de préparation.** Ajoutez le kit, complétez `td-blue-green/images.env` et gardez `blue` dans `active-color.txt`. Renseignez `IMAGE_REPOSITORY` avec le nom de votre image GHCR en minuscules, sans tag. Copiez le SHA complet du TD 1 dans `BLUE_SHA`, puis celui du merge de la PR métier dans `GREEN_SHA`. Les deux images doivent être compatibles avec l’architecture du poste.
3. Dans cette même PR de préparation, ajoutez la step suivante dans le job local `deploy`, après la vérification de `/version` sur l’API principale. Si les steps précédentes vérifient que le commit est encore à la tête de main, appliquez la même condition à celles du kit. Mergez la PR et attendez la fin du run.

```yaml
- name: Déployer Blue et Green
  shell: bash
  run: bash td-blue-green/deploy.sh
```

Le runner télécharge vos deux images avec la connexion Docker à GHCR déjà utilisée au TD 1. Au premier lancement, il récupère aussi Nginx sur Docker Hub. Son projet Compose `supermarket-blue-green` réutilise le réseau externe `supermarket-td_default`.

4. **Tester les deux versions.** Consultez `http://127.0.0.1:8081/version`. Envoyez le panier ci-dessous au même port et relevez le montant. Blue doit servir **80 centimes**. Depuis la racine de votre clone à jour, lancez `bash td-blue-green/check.sh green`. Le script fourni contacte Green directement sur le réseau Docker. Vous devez lire son SHA et **75 centimes**, tandis que le client sur le port 8081 reçoit toujours la réponse de Blue.
5. **PR de bascule.** Changez uniquement `blue` en `green` dans `td-blue-green/active-color.txt`. Après le merge, le runner prépare les conteneurs, contrôle le SHA et le ticket du candidat, puis recharge Nginx. Appelez de nouveau `/version` et `/checkout` sur le port 8081. Vous devez désormais retrouver Green au SHA publié et le ticket à 75 centimes.

```bash
curl -fsS -H "Content-Type: application/json" \
  -d '{"items":[{"product_id":"apples","quantity":500}]}' \
  http://127.0.0.1:8081/checkout
```

## TD 3 · Placer votre test E2E avant la bascule

Écrivez un test dans `tests/e2e/`, à la racine du dépôt. Le scénario porte sur **500 g de pommes** à 199 centimes le kilogramme. Envoyez le panier à `/checkout` sur l’URL fournie par la variable `BASE_URL`. Vérifiez le statut HTTP et comparez `total_cents` à `int(os.environ["EXPECTED_TOTAL_CENTS"])`. Votre test pourra ainsi s’exécuter contre chaque version. Dans le job hébergé des checks, ciblez les tests unitaires et d’intégration. Les tests de `tests/e2e/` s’exécutent dans le job local qui héberge les deux API.

Dans le workflow, remplacez la step unique du TD 2 par ces trois steps, après le contrôle de `/version` sur l’API principale. Assurez-vous que `uv` est disponible pour ce job du runner local, par exemple avec la step `astral-sh/setup-uv` utilisée en cours. Gardez l’enchaînement habituel des steps GitHub Actions pour que la dernière s’exécute uniquement si les précédentes réussissent.

```yaml
- name: Préparer les deux versions
  shell: bash
  run: bash td-blue-green/deploy.sh prepare

- name: Tester le candidat
  shell: bash
  run: bash td-blue-green/test-candidate.sh

- name: Basculer le trafic
  shell: bash
  run: bash td-blue-green/deploy.sh promote
```

- **Prepare** récupère les deux images et attend que les deux API répondent à leur healthcheck. Nginx conserve sa route actuelle.
- **Test** lit `active-color.txt`. Docker attribue à chaque API un port libre accessible uniquement sur `127.0.0.1`. Le script retrouve le port de la couleur demandée, fournit son URL directe dans `BASE_URL` et le montant attendu dans `EXPECTED_TOTAL_CENTS`, puis exécute `uv run --locked pytest tests/e2e -v` à la racine du dépôt. Le test atteint ainsi le candidat, même quand Nginx sert encore l’autre couleur.
- **Promote** vérifie que le candidat renvoie le bon SHA et le bon ticket, puis valide la configuration de Nginx et la recharge. Un dernier appel vérifie la réponse en passant par le proxy.

Si Green reçoit déjà le trafic depuis la fin du TD 2, ce run laisse le client sur Green. Le test est désormais en place pour les prochaines bascules. Si votre test échoue, GitHub Actions laisse la step de promotion de côté et Nginx conserve la route précédente.

## Bonus · Revert sur l’API principale

Pour revenir à la remise de 20 % sur le **port 8000**, ouvrez une PR de revert de la **PR métier du TD 2**. Après son merge, vérifiez le nouveau SHA sur `/version` et le ticket à 80 centimes sur `/checkout`, tous deux sur le port 8000. Le test E2E du TD 3 continue de viser le candidat blue-green. Sur le port **8081**, le proxy continue de servir l’image Green épinglée et son ticket à 75 centimes.

## Nettoyage

Depuis la racine du clone, lancez `bash td-blue-green/clean.sh`. Cette commande retire uniquement les trois conteneurs du projet blue-green. À la fin du module, nettoyez ensuite Gatus si vous l’avez déployé, puis la stack principale. Retirez les steps blue-green du workflow pour éviter de les relancer lors d’un futur déploiement.
