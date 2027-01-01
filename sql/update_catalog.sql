
BEGIN;

-- Проверяем, что промежуточная таблица не пуста.
DO $$
BEGIN
    IF NOT EXISTS (
        SELECT 1 FROM supplier_products_staging
    ) THEN
        RAISE EXCEPTION 'Staging table is empty. Update cancelled.';
    END IF;
END $$;

-- Добавляем правила для новых товаров.
-- Существующие решения include/exclude не изменяем.
INSERT INTO product_rules (article, status)
SELECT article, 'pending'
FROM supplier_products_staging
ON CONFLICT (article) DO NOTHING;

-- Обновляем актуальный каталог.
-- Правила product_rules при этом не удаляются.
TRUNCATE TABLE supplier_products;

INSERT INTO supplier_products (
    article,
    supplier_code,
    manufacturer,
    product_name,
    stock_1,
    warehouse_1,
    stock_2,
    warehouse_2,
    price_pln,
    deposit_pln
)
SELECT
    article,
    supplier_code,
    manufacturer,
    product_name,
    stock_1,
    warehouse_1,
    stock_2,
    warehouse_2,
    price_pln,
    deposit_pln
FROM supplier_products_staging;

COMMIT;
