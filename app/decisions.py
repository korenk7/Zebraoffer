
import os

import psycopg
from fastapi import APIRouter, HTTPException

from typing import Literal
from pydantic import BaseModel, Field

router = APIRouter(prefix="/api/review", tags=["Review"])


class ProductDecision(BaseModel):
    article: str = Field(min_length=1, max_length=200)
    status: Literal["include", "exclude"]


@router.patch("/decision")
def save_decision(decision: ProductDecision):
    try:
        with psycopg.connect(
            host=os.environ["DB_HOST"],
            port=int(os.environ["DB_PORT"]),
            dbname=os.environ["DB_NAME"],
            user=os.environ["DB_USER"],
            password=os.environ["DB_PASSWORD"],
            connect_timeout=5,
        ) as conn:
            with conn.cursor() as cur:
                cur.execute(
                    """
                    UPDATE product_rules
                    SET status = %s,
                        updated_at = NOW()
                    WHERE article = %s
                      AND status = 'pending'
                    RETURNING article, status
                    """,
                    (decision.status, decision.article),
                )
                result = cur.fetchone()

                if result is None:
                    raise HTTPException(
                        status_code=409,
                        detail="Article not found or already reviewed",
                    )

        return {
            "article": result[0],
            "status": result[1],
            "saved": True,
        }

    except HTTPException:
        raise
    except Exception:
        raise HTTPException(
            status_code=503,
            detail="Unable to save decision",
        )
