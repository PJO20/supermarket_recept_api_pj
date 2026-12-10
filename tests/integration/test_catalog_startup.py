"""Vérifier qu'au démarrage l'API lit son catalogue en base quand DATABASE_URL est définie.

La lecture PostgreSQL est remplacée par une fonction qui renvoie des lignes : aucune base,
aucun réseau. Seul le branchement entre la variable, la lecture et le moteur est vérifié.
"""

from collections.abc import Iterator

import pytest
from fastapi.testclient import TestClient

from supermarket_receipt_api import main
from supermarket_receipt_api.checkout import CATALOG


@pytest.fixture
def restore_catalog() -> Iterator[None]:
    """Remettre le catalogue par défaut après un démarrage qui l'a remplacé.

    Yields:
        None: Le test s'exécute ; CATALOG retrouve ensuite son contenu initial.
    """
    saved = dict(CATALOG)
    yield
    CATALOG.clear()
    CATALOG.update(saved)


def test_startup_reads_prices_from_the_database(
    monkeypatch: pytest.MonkeyPatch, restore_catalog: None
) -> None:
    """Avec DATABASE_URL, le prix lu en base sert au ticket ; la promotion vient du code.

    Args:
        monkeypatch (pytest.MonkeyPatch): Remplace la variable et la lecture en base.
        restore_catalog (None): Fixture qui remet le catalogue par défaut.

    Returns:
        None: Deux laits à 110 centimes donnent 220 ; 1 kg de pommes garde 25 % de remise.
    """
    requested: list[str] = []

    def fake_fetch_products(database_url: str) -> list[tuple[str, str, str, int]]:
        """Fournir des prix de test et enregistrer la connexion demandée.

        Args:
            database_url (str): Adresse transmise par le démarrage de l’API.

        Returns:
            list[tuple[str, str, str, int]]: Deux produits sans connexion réelle.
        """
        requested.append(database_url)
        return [("apples", "Pommes", "gram", 199), ("milk", "Brique de lait", "piece", 110)]

    monkeypatch.setenv("DATABASE_URL", "postgresql://essai@db/supermarket")
    monkeypatch.setattr(main, "fetch_products", fake_fetch_products)

    with TestClient(main.app) as client:
        milk = client.post("/checkout", json={"items": [{"product_id": "milk", "quantity": 2}]})
        apples = client.post(
            "/checkout", json={"items": [{"product_id": "apples", "quantity": 1000}]}
        )
        catalog = client.get("/catalog").json()["products"]

    assert requested == ["postgresql://essai@db/supermarket"]
    assert milk.json()["total_cents"] == 220
    assert apples.json()["discount_cents"] == 50
    assert [product["product_id"] for product in catalog] == ["apples", "milk"]


def test_startup_without_database_url_keeps_the_default_catalog(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    """Sans DATABASE_URL, l'API ne tente aucune lecture en base.

    Args:
        monkeypatch (pytest.MonkeyPatch): Retire la variable et interdit la lecture en base.

    Returns:
        None: Le lait reste à 100 centimes.
    """

    def forbidden_fetch(database_url: str) -> list[tuple[str, str, str, int]]:
        """Interdire toute lecture SQL dans ce scénario sans DATABASE_URL.

        Args:
            database_url (str): Adresse qu’une lecture inattendue aurait reçue.

        Returns:
            list[tuple[str, str, str, int]]: Aucun résultat, car l’appel est interdit.

        Raises:
            AssertionError: Si le démarrage tente une lecture SQL.
        """
        raise AssertionError("aucune lecture en base attendue")

    monkeypatch.delenv("DATABASE_URL", raising=False)
    monkeypatch.setattr(main, "fetch_products", forbidden_fetch)

    with TestClient(main.app) as client:
        response = client.post("/checkout", json={"items": [{"product_id": "milk", "quantity": 2}]})

    assert response.json()["total_cents"] == 200
