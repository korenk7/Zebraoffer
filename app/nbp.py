import os
import json
from decimal import Decimal
from urllib.request import urlopen, Request

import psycopg

NBP_URL = (
    "https://api.nbp.pl/api/exchangerates/"
    "rates/a/eur/last/1/?format=json"
)


def update_nbp_rate():
    if os.getenv("ZEBRA_STAGING") == "1":
        rate = {
            "mid": "4.3200",
            "effectiveDate": "2026-12-31",
            "no": "STAGING-ONLY",
        }
    else:
        request = Request(
            NBP_URL,
            headers={"User-Agent": "ZebraOffer/1.0"}
        )

        with urlopen(request, timeout=15) as response:
            data = json.load(response)

        rate = data["rates"][0]

    nbp_rate = Decimal(str(rate["mid"]))
    nbp_date = rate["effectiveDate"]
    nbp_table_no = rate["no"]

    if nbp_rate <= 0:
        raise ValueError("Invalid NBP rate")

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
                UPDATE offer_settings
                SET nbp_rate = %s,
                    nbp_date = %s,
                    nbp_table_no = %s,
                    updated_at = NOW()
                WHERE id = 1
                """,
                (nbp_rate, nbp_date, nbp_table_no),
            )

    return {
        "nbp_rate": str(nbp_rate),
        "nbp_date": nbp_date,
        "nbp_table_no": nbp_table_no,
    }


if __name__ == "__main__":
    print(update_nbp_rate())
