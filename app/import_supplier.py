
import csv
import os
import sys
from decimal import Decimal

import psycopg

CSV_PATH = "/data/incoming/VIP_PORTAL_3189470_File_1.csv"


def clean_lines(file):
    for line in file:
        yield line.replace("\x00", "")


def parse_stock(value):
    quantity = Decimal(value.strip() or "0")
    if not quantity.is_finite() or quantity < 0:
        raise ValueError("Invalid stock")
    if quantity != quantity.to_integral_value():
        raise ValueError("Fractional stock")
    return int(quantity)


def parse_price(value):
    price = Decimal(value.strip() or "0")
    if not price.is_finite() or price < 0:
        raise ValueError("Invalid price")
    return price


def main():
    conn = psycopg.connect(
        host=os.environ["DB_HOST"],
        port=os.environ["DB_PORT"],
        dbname=os.environ["DB_NAME"],
        user=os.environ["DB_USER"],
        password=os.environ["DB_PASSWORD"],
    )

    try:
        with conn.transaction():
            with conn.cursor() as cur:
                cur.execute("""
                    CREATE TEMP TABLE import_raw (
                        line_number BIGINT,
                        article TEXT,
                        supplier_code TEXT,
                        manufacturer TEXT,
                        product_name TEXT,
                        stock_1 INTEGER,
                        warehouse_1 TEXT,
                        stock_2 INTEGER,
                        warehouse_2 TEXT,
                        price_pln NUMERIC(14,2),
                        deposit_pln NUMERIC(14,2)
                    ) ON COMMIT DROP
                """)

                count = 0

                with open(
                    CSV_PATH,
                    encoding="cp1250",
                    errors="replace",
                    newline=""
                ) as file:
                    reader = csv.reader(
                        clean_lines(file),
                        delimiter=";"
                    )

                    with cur.copy("""
                        COPY import_raw (
                            line_number, article, supplier_code,
                            manufacturer, product_name,
                            stock_1, warehouse_1,
                            stock_2, warehouse_2,
                            price_pln, deposit_pln
                        ) FROM STDIN
                    """) as copy:
                        for row in reader:
                            count += 1

                            if len(row) != 11:
                                raise ValueError(
                                    f"Line {count}: expected 11 columns"
                                )

                            article = row[1].strip()

                            if not article or "\ufffd" in article:
                                raise ValueError(
                                    f"Line {count}: invalid article"
                                )

                            copy.write_row((
                                count,
                                article,
                                row[0].strip(),
                                row[2].strip(),
                                row[9].strip(),
                                parse_stock(row[3]),
                                row[4].strip(),
                                parse_stock(row[5]),
                                row[6].strip(),
                                parse_price(row[7]),
                                parse_price(row[8]),
                            ))

                cur.execute("TRUNCATE supplier_products_staging")

                cur.execute("""
                    INSERT INTO supplier_products_staging (
                        article, supplier_code, manufacturer,
                        product_name, stock_1, warehouse_1,
                        stock_2, warehouse_2,
                        price_pln, deposit_pln
                    )
                    SELECT
                        article, supplier_code, manufacturer,
                        product_name, stock_1, warehouse_1,
                        stock_2, warehouse_2,
                        price_pln, deposit_pln
                    FROM (
                        SELECT *,
                            ROW_NUMBER() OVER (
                                PARTITION BY article
                                ORDER BY stock_1 + stock_2 DESC,
                                         line_number ASC
                            ) AS rn
                        FROM import_raw
                    ) ranked
                    WHERE rn = 1
                """)

                cur.execute(
                    "SELECT COUNT(*) FROM supplier_products_staging"
                )
                unique_count = cur.fetchone()[0]

                print(f"CSV rows: {count}")
                print(f"Unique products: {unique_count}")
                print(f"Duplicates resolved: {count - unique_count}")
                print("Staging import completed successfully")

    finally:
        conn.close()


if __name__ == "__main__":
    try:
        main()
    except Exception as exc:
        print(f"Import failed: {exc}", file=sys.stderr)
        sys.exit(1)
