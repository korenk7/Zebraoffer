import os
from decimal import Decimal

import psycopg
from psycopg.rows import dict_row
from fastapi import APIRouter, HTTPException
from pydantic import BaseModel, Field

router = APIRouter(
    prefix="/api/settings",
    tags=["Settings"]
)


def get_connection():
    return psycopg.connect(
        host=os.environ["DB_HOST"],
        port=int(os.environ["DB_PORT"]),
        dbname=os.environ["DB_NAME"],
        user=os.environ["DB_USER"],
        password=os.environ["DB_PASSWORD"],
        row_factory=dict_row,
        connect_timeout=5,
    )


class PriceSettings(BaseModel):
    rate_adjustment: Decimal = Field(
        ge=0, decimal_places=2
    )
    markup_percent: Decimal = Field(
        ge=0, decimal_places=2
    )


@router.get("")
def get_settings():
    try:
        with get_connection() as conn:
            with conn.cursor() as cur:
                cur.execute(
                    "SELECT * FROM offer_settings WHERE id = 1"
                )
                settings = cur.fetchone()

        if settings is None:
            raise HTTPException(
                status_code=404,
                detail="Settings not found"
            )

        adjustment = settings["rate_adjustment"]
        nbp = settings["nbp_rate"]

        settings["commercial_rate"] = (
            nbp - adjustment
            if nbp is not None and adjustment is not None
            else None
        )

        return settings

    except HTTPException:
        raise
    except Exception:
        raise HTTPException(
            status_code=503,
            detail="Unable to load settings"
        )


@router.put("")
def update_settings(data: PriceSettings):
    try:
        with get_connection() as conn:
            with conn.cursor() as cur:
                cur.execute(
                    """
                    UPDATE offer_settings
                    SET rate_adjustment = %s,
                        markup_percent = %s,
                        updated_at = NOW()
                    WHERE id = 1
                      AND nbp_rate > %s
                    RETURNING id
                    """,
                    (
                        data.rate_adjustment,
                        data.markup_percent,
                        data.rate_adjustment,
                    ),
                )

                if cur.fetchone() is None:
                    raise HTTPException(
                        status_code=422,
                        detail="Adjustment must be below NBP rate"
                    )

        return {"saved": True}

    except HTTPException:
        raise
    except Exception:
        raise HTTPException(
            status_code=503,
            detail="Unable to save settings"
        )
