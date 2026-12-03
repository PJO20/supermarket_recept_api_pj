"""Vérifier la construction du catalogue : produits et prix en données, promotions dans le code.

Ces tests n'ouvrent aucune connexion PostgreSQL ; ils lisent seulement db/init.sql.
"""

import re
from collections.abc import Iterator
from pathlib import Path

import pytest

from supermarket_receipt_api.checkout import (
    CATALOG,
    DEFAULT_PRODUCTS,
    Product,
    build_catalog,
    get_product,
    make_product,
    replace_catalog,
)

INIT_SQL = Path(__file__).resolve().parents[2] / "db" / "init.sql"


@pytest.fixture
def restore_catalog() -> Iterator[None]:
    """Remettre le catalogue par défaut après un test qui le remplace.

    Yields:
        None: Le test s'exécute ; CATALOG retrouve ensuite son contenu initial.
    """
    saved = dict(CATALOG)
    yield
    CATALOG.clear()
    CATALOG.update(saved)


def test_make_product_takes_the_promotion_from_the_code() -> None:
    """Associer aux pommes la remise de 20 % définie dans PROMOTIONS.

    Returns:
        None: Le produit garde son prix et reçoit l'offre du code.
    """
    assert make_product("apples", "Pommes", "gram", 199) == Product(
        "apples", "Pommes", "gram", 199, "percentage", 20
    )


def test_make_product_without_rule_has_no_promotion() -> None:
    """Un produit ajouté en base, sans règle dans le code, n'a pas de promotion.

    Returns:
        None: L'offre vaut "none" et le pourcentage 0.
    """
    assert make_product("bread", "Pain", "piece", 120) == Product(
        "bread", "Pain", "piece", 120, "none", 0
    )


@pytest.mark.parametrize(
    ("row", "error"),
    [
        (("milk", "Brique de lait", "liter", 100), ValueError),
        (("milk", "Brique de lait", "piece", -1), ValueError),
        (("milk", "", "piece", 100), ValueError),
        (("", "Brique de lait", "piece", 100), ValueError),
        (("milk", "Brique de lait", "piece", True), TypeError),
        (("milk", "Brique de lait", "piece", "100"), TypeError),
    ],
)
def test_make_product_rejects_an_invalid_row(row: tuple[object, ...], error: type) -> None:
    """Refuser une unité inconnue, un prix négatif ou de mauvais type, un texte vide.

    Args:
        row (tuple[object, ...]): Ligne (identifiant, nom, unité, prix) invalide.
        error (type): Exception attendue.

    Returns:
        None: La ligne est refusée explicitement.
    """
    with pytest.raises(error):
        make_product(*row)


def test_build_catalog_keeps_the_order_of_the_rows() -> None:
    """Construire un catalogue indexé par identifiant, dans l'ordre des lignes.

    Returns:
        None: Les identifiants suivent l'ordre fourni.
    """
    catalog = build_catalog([("rice", "Sac de riz", "piece", 249), ("milk", "Lait", "piece", 100)])

    assert list(catalog) == ["rice", "milk"]
    assert catalog["rice"].discount_percent == 10


@pytest.mark.parametrize(
    "rows",
    [
        [],
        [("milk", "Brique de lait", "piece", 100), ("milk", "Lait", "piece", 90)],
    ],
)
def test_build_catalog_rejects_an_empty_or_duplicated_catalog(
    rows: list[tuple[str, str, str, int]],
) -> None:
    """Refuser un catalogue vide ou un identifiant en double.

    Args:
        rows (list[tuple[str, str, str, int]]): Lignes invalides ensemble.

    Returns:
        None: La construction échoue avec ValueError.
    """
    with pytest.raises(ValueError):
        build_catalog(rows)


def test_replace_catalog_changes_the_products_seen_by_the_engine(restore_catalog: None) -> None:
    """Après remplacement, get_product lit le nouveau prix.

    Args:
        restore_catalog (None): Fixture qui remet le catalogue par défaut.

    Returns:
        None: Le lait vaut 110 centimes et les pommes ne sont plus au catalogue.
    """
    replace_catalog(build_catalog([("milk", "Brique de lait", "piece", 110)]))

    assert get_product("milk").unit_price_cents == 110
    with pytest.raises(ValueError):
        get_product("apples")


def test_replace_catalog_rejects_an_empty_catalog(restore_catalog: None) -> None:
    """Ne jamais vider le catalogue du moteur.

    Args:
        restore_catalog (None): Fixture qui remet le catalogue par défaut.

    Returns:
        None: ValueError est levée et le catalogue reste inchangé.
    """
    with pytest.raises(ValueError):
        replace_catalog({})
    assert len(CATALOG) == len(DEFAULT_PRODUCTS)


def test_init_sql_inserts_the_default_products() -> None:
    """Garder identiques les lignes de db/init.sql et le catalogue par défaut du code.

    Returns:
        None: Les quatre lignes insérées sont celles de DEFAULT_PRODUCTS.
    """
    rows = re.findall(r"\('(\w+)', '([^']+)', '(\w+)', (\d+)\)", INIT_SQL.read_text("utf-8"))

    assert [(pid, name, unit, int(price)) for pid, name, unit, price in rows] == list(
        DEFAULT_PRODUCTS
    )
