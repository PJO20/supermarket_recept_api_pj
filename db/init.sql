-- Catalogue Supermarket Receipt : produits et prix. Les promotions restent dans le code
-- (PROMOTIONS dans src/supermarket_receipt_api/checkout.py).
-- L'image postgres n'exécute ce script qu'au premier démarrage, sur un volume de données vide.
-- Ces lignes doivent rester identiques à DEFAULT_PRODUCTS (vérifié par tests/unit/test_catalog.py).

CREATE TABLE products (
    product_id TEXT PRIMARY KEY,
    name TEXT NOT NULL CHECK (name <> ''),
    unit TEXT NOT NULL CHECK (unit IN ('piece', 'gram')),
    unit_price_cents INTEGER NOT NULL CHECK (unit_price_cents >= 0)
);

INSERT INTO products (product_id, name, unit, unit_price_cents) VALUES
    ('toothbrush', 'Brosse à dents', 'piece', 99),
    ('apples', 'Pommes', 'gram', 199),
    ('rice', 'Sac de riz', 'piece', 249),
    ('milk', 'Brique de lait', 'piece', 100);
