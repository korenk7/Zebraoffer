import csv
import os
from datetime import datetime
from decimal import Decimal, ROUND_HALF_UP
from pathlib import Path
from zoneinfo import ZoneInfo

import psycopg
from psycopg.rows import dict_row


EXPORT_DIR = Path("/opt/zebra-offer/exports")


def money(value):
    return value.quantize(
        Decimal("0.01"),
        rounding=ROUND_HALF_UP
    )


def export_csv():
    EXPORT_DIR.mkdir(parents=True, exist_ok=True)

    with psycopg.connect(
        host=os.environ["DB_HOST"],
        port=int(os.environ["DB_PORT"]),
        dbname=os.environ["DB_NAME"],
        user=os.environ["DB_USER"],
        password=os.environ["DB_PASSWORD"],
        row_factory=dict_row,
        connect_timeout=5,
    ) as conn:

        with conn.cursor() as cur:
            cur.execute("""
                SELECT nbp_rate, nbp_date,
                       rate_adjustment, markup_percent
                FROM offer_settings
                WHERE id = 1
            """)

            settings = cur.fetchone()

            if (
                not settings
                or settings["nbp_rate"] is None
                or settings["rate_adjustment"] is None
                or settings["markup_percent"] is None
            ):
                raise RuntimeError(
                    "Price settings are incomplete"
                )

            commercial_rate = (
                settings["nbp_rate"]
                - settings["rate_adjustment"]
            )

            if commercial_rate <= 0:
                raise RuntimeError("Invalid commercial rate")

            markup_factor = (
                Decimal("1")
                + settings["markup_percent"] / Decimal("100")
            )

            timestamp = datetime.now(
                ZoneInfo("Europe/Warsaw")
            ).strftime("%Y%m%d_%H%M%S")

            filename = f"zebra_offer_{timestamp}.csv"
            filepath = EXPORT_DIR / filename
            temporary_path = EXPORT_DIR / (filename + ".tmp")

            count = 0

            try:
                with conn.cursor(name="offer_export") as products_cur:
                    products_cur.execute("""
                        SELECT
                            s.article,
                            s.manufacturer,
                            s.supplier_code,
                            s.product_name,
                            s.stock_1 + s.stock_2 AS stock,
                            s.price_pln,
                            s.deposit_pln
                        FROM supplier_products s
                        JOIN product_rules r
                          ON r.article = s.article
                        WHERE r.status = 'include'
                          AND s.stock_1 + s.stock_2 > 0
                          AND s.price_pln > 0
                        ORDER BY s.article
                    """)

                    with temporary_path.open(
                        "w",
                        newline="",
                        encoding="utf-8"
                    ) as file:
                        writer = csv.writer(
                            file,
                            delimiter=";"
                        )

                        writer.writerow([
                            "article",
                            "manufacturer",
                            "supplier_code",
                            "product_name",
                            "stock",
                            "price_eur",
                        ])

                        for product in products_cur:
                            price_eur = money(
                                (
                                    product["price_pln"] * markup_factor
                                    + product["deposit_pln"]
                                ) / commercial_rate
                            )

                            writer.writerow([
                                product["article"],
                                product["manufacturer"] or "",
                                product["supplier_code"] or "",
                                product["product_name"] or "",
                                product["stock"],
                                f"{price_eur:.2f}",
                            ])

                            count += 1

                temporary_path.replace(filepath)

            except Exception:
                temporary_path.unlink(missing_ok=True)
                raise

    return {
        "filename": filename,
        "products": count,
        "commercial_rate": str(commercial_rate),
        "markup_percent": str(settings["markup_percent"]),
    }


if __name__ == "__main__":
    print(export_csv())
