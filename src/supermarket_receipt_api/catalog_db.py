"""Lire les produits et les prix dans PostgreSQL, au démarrage de l'API.

Les promotions restent dans le code (PROMOTIONS dans checkout.py). Ce module ne sert que si la
variable DATABASE_URL est définie : les tests unitaires et d'intégration n'ont pas besoin de base.
La table products est créée et remplie par db/init.sql.
"""

import psycopg

PRODUCTS_QUERY = "SELECT product_id, name, unit, unit_price_cents FROM products ORDER BY product_id"


def fetch_products(database_url: str) -> list[tuple[str, str, str, int]]:
    """Lire toutes les lignes de la table products.

    Ouvre une connexion le temps de la requête, puis la ferme ; aucune écriture en base.

    Args:
        database_url (str): Chaîne de connexion PostgreSQL, par exemple
            "postgresql://supermarket:motdepasse@db:5432/supermarket".

    Returns:
        list[tuple[str, str, str, int]]: Lignes (product_id, name, unit, unit_price_cents),
        triées par identifiant.

    Raises:
        psycopg.OperationalError: Si la base est injoignable ou refuse la connexion.
        psycopg.errors.UndefinedTable: Si la table products n'existe pas.
    """
    with psycopg.connect(database_url, connect_timeout=5) as connection:
        return connection.execute(PRODUCTS_QUERY).fetchall()
