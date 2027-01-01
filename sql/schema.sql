
CREATE TABLE IF NOT EXISTS supplier_products (
    article TEXT PRIMARY KEY,
    supplier_code TEXT,
    manufacturer TEXT,
    product_name TEXT,

    stock_1 INTEGER NOT NULL DEFAULT 0,
    warehouse_1 TEXT,

    stock_2 INTEGER NOT NULL DEFAULT 0,
    warehouse_2 TEXT,

    price_pln NUMERIC(14, 2),
    deposit_pln NUMERIC(14, 2) NOT NULL DEFAULT 0,

    updated_at TIMESTAMPTZ NOT NULL DEFAULT NOW()
);

CREATE TABLE IF NOT EXISTS product_rules (
    article TEXT PRIMARY KEY,

    status TEXT NOT NULL DEFAULT 'pending'
        CHECK (status IN ('include', 'exclude', 'pending')),

    updated_at TIMESTAMPTZ NOT NULL DEFAULT NOW()
);

CREATE INDEX IF NOT EXISTS idx_supplier_products_manufacturer
    ON supplier_products (manufacturer);

CREATE INDEX IF NOT EXISTS idx_product_rules_status
    ON product_rules (status);

CREATE TABLE IF NOT EXISTS supplier_products_staging
(LIKE supplier_products INCLUDING DEFAULTS);