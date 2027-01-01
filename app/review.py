
import os

import psycopg
from psycopg.rows import dict_row
from fastapi import APIRouter, HTTPException, Query

router = APIRouter(prefix="/api/review", tags=["Review"])


@router.get("/products")
def get_pending_products(
    limit: int = Query(default=50, ge=1, le=100),
    offset: int = Query(default=0, ge=0),
    search: str = Query(default="", max_length=100),
sort: str = Query(default="article", pattern="^(article|name_asc|name_desc)$"),
):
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
                    SELECT
                        s.article,
                        s.manufacturer,
                        s.product_name,
                        s.price_pln,
                        s.stock_1 + s.stock_2 AS total_stock
                    FROM supplier_products s
                    JOIN product_rules r
                        ON r.article = s.article
                    WHERE r.status = 'pending'
                      AND (
                          %(search)s = ''
                          OR s.article ILIKE '%%' || %(search)s || '%%'
                          OR s.manufacturer ILIKE '%%' || %(search)s || '%%'
                          OR s.product_name ILIKE '%%' || %(search)s || '%%'
                      )
                    ORDER BY
			CASE WHEN %(sort)s = 'name_asc'
     			   THEN s.product_name END ASC NULLS LAST,
   			 CASE WHEN %(sort)s = 'name_desc'
       				 THEN s.product_name END DESC NULLS LAST,
   			 s.article ASC
                    LIMIT %(limit)s
                    OFFSET %(offset)s
                    """,
                    {
                        "search": search,
			"sort": sort,
                        "limit": limit,
                        "offset": offset,
                    },
                )
                products = cur.fetchall()

        return {
            "products": products,
            "limit": limit,
            "offset": offset,
        }

    except Exception:
        raise HTTPException(
            status_code=503,
            detail="Unable to load products",
        )
