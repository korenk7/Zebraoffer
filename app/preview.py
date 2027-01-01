import os
from decimal import Decimal, ROUND_HALF_UP

import psycopg
from psycopg.rows import dict_row
from fastapi import APIRouter, HTTPException

router = APIRouter(prefix="/api/offer", tags=["Offer"])


def money(value: Decimal) -> Decimal:
    return value.quantize(Decimal("0.01"), rounding=ROUND_HALF_UP)


@router.get("/preview")
def preview_offer():
    try:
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
                cur.execute(
                    """
                    SELECT nbp_rate, nbp_date, rate_adjustment, markup_percent
                    FROM offer_settings
                    WHERE id = 1
                    """
                )
                settings = cur.fetchone()

                if (
                    settings is None
                    or settings["nbp_rate"] is None
                    or settings["rate_adjustment"] is None
                    or settings["markup_percent"] is None
                ):
                    raise HTTPException(
                        status_code=409,
                        detail="Price settings are incomplete",
                    )

                commercial_rate = (
                    settings["nbp_rate"] - settings["rate_adjustment"]
                )
                if commercial_rate <= 0:
                    raise HTTPException(
                        status_code=409,
                        detail="Invalid commercial rate",
                    )

                cur.execute(
                    """
                    SELECT
                        s.article,
                        s.manufacturer,
                        s.product_name,
                        s.price_pln,
                        s.deposit_pln,
                        s.stock_1 + s.stock_2 AS stock
                    FROM supplier_products s
                    JOIN product_rules r ON r.article = s.article
                    WHERE r.status = 'include'
                      AND s.stock_1 + s.stock_2 > 0
                      AND s.price_pln > 0
                    ORDER BY s.article
                    LIMIT 50
                    """
                )
                products = cur.fetchall()

        markup_factor = (
            Decimal("1")
            + settings["markup_percent"] / Decimal("100")
        )

        result = []
        for product in products:
            total_eur = money(
                (
                    product["price_pln"] * markup_factor
                    + product["deposit_pln"]
                ) / commercial_rate
            )
            result.append(
                {
                    "article": product["article"],
                    "manufacturer": product["manufacturer"],
                    "product_name": product["product_name"],
                    "stock": product["stock"],
                    "price_eur": float(total_eur),
                }
            )

        return {
            "nbp_rate": float(settings["nbp_rate"]),
            "nbp_date": settings["nbp_date"],
            "commercial_rate": float(commercial_rate),
            "markup_percent": float(settings["markup_percent"]),
            "products": result,
        }

    except HTTPException:
        raise
    except Exception:
        raise HTTPException(
            status_code=503,
            detail="Unable to generate preview",
        )
