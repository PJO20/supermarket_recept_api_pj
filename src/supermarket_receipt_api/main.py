"""Exposer le catalogue et le calcul des tickets avec FastAPI."""

import os
from collections.abc import AsyncIterator
from contextlib import asynccontextmanager
from dataclasses import asdict

from fastapi import FastAPI, HTTPException

from supermarket_receipt_api.catalog_db import fetch_products
from supermarket_receipt_api.checkout import CATALOG, build_catalog, checkout, replace_catalog
from supermarket_receipt_api.schemas import CheckoutRequest, ReceiptResponse


@asynccontextmanager
async def lifespan(app: FastAPI) -> AsyncIterator[None]:
    """Charger les produits depuis PostgreSQL au démarrage, si DATABASE_URL est définie.

    Sans DATABASE_URL, l'API garde le catalogue par défaut du code. Avec elle, une base
    injoignable ou un catalogue invalide arrête le démarrage : aucun repli silencieux. Le
    catalogue est lu une seule fois ; un prix modifié en base demande un redémarrage.

    Args:
        app (FastAPI): Application qui démarre ; elle n'est pas modifiée.

    Yields:
        None: La main revient à FastAPI pendant que l'API sert les requêtes.

    Raises:
        psycopg.Error: Si la lecture de la base échoue.
        TypeError: Si une ligne de la table contient un champ du mauvais type.
        ValueError: Si les lignes lues ne forment pas un catalogue valide.
    """
    database_url = os.environ.get("DATABASE_URL")
    if database_url:
        replace_catalog(build_catalog(fetch_products(database_url)))
    yield


app = FastAPI(
    title="Supermarket Receipt API",
    description="Fil rouge du module Usine logicielle & CI/CD",
    lifespan=lifespan,
)


@app.get("/health")
def health() -> dict[str, str]:
    """Indiquer que le processus HTTP répond.

    Aucun effet de bord ; cette sonde ne vérifie aucune dépendance externe.

    Returns:
        dict[str, str]: Dictionnaire contenant "status" égal à "ok".
    """
    return {"status": "ok"}


@app.get("/version")
def version() -> dict[str, str]:
    """Exposer la version déclarée dans l'environnement du processus.

    Lit une variable d'environnement sans modifier le processus ni le système.

    Returns:
        dict[str, str]: Valeur de APP_VERSION sous la clé "version", ou "dev" si absente.
    """
    return {"version": os.environ.get("APP_VERSION", "dev")}


@app.get("/catalog")
def read_catalog() -> dict[str, list[dict[str, object]]]:
    """Renvoyer les produits du catalogue et leurs offres.

    Aucun effet de bord ; les appels suivants ne dépendent pas des réponses précédentes. Le
    catalogue est celui du code, ou celui de PostgreSQL lu au démarrage.

    Returns:
        dict[str, list[dict[str, object]]]: Dictionnaire dont la clé "products" contient
        une liste de copies sérialisables en JSON des produits du catalogue.
    """
    return {"products": [asdict(product) for product in CATALOG.values()]}


@app.post("/checkout", response_model=ReceiptResponse)
def create_receipt(request: CheckoutRequest) -> ReceiptResponse:
    """Calculer un ticket avec le vrai moteur métier pour un panier JSON validé.

    Aucun effet de bord, mock, persistance, paiement ni appel à un service extérieur.

    Args:
        request (CheckoutRequest): Panier validé par FastAPI.

    Returns:
        ReceiptResponse: Ticket calculé et validé pour la réponse JSON.

    Raises:
        HTTPException: Avec le statut 422 pour un produit inconnu ou une autre valeur
            métier invalide.
    """
    try:
        receipt = checkout([item.model_dump() for item in request.items])
    except ValueError as error:
        raise HTTPException(status_code=422, detail=str(error)) from error
    return ReceiptResponse.model_validate(receipt)
