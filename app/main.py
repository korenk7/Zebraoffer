
import os

import psycopg
from fastapi import FastAPI, HTTPException
from fastapi.responses import FileResponse
from app.review import router as review_router
from app.decisions import router as decisions_router
from app.settings import router as settings_router
from app.preview import router as preview_router

app = FastAPI(
    title="Zebra Offer",
    version="0.1.0"
)
app.include_router(review_router)
app.include_router(decisions_router)
app.include_router(settings_router)
app.include_router(preview_router)

@app.get("/health")
def health():
    return {
        "status": "ok",
        "application": "Zebra Offer",
        "version": "0.1.0"
    }


@app.get("/health/db")
def database_health():
    try:
        with psycopg.connect(
            host=os.environ["DB_HOST"],
            port=int(os.environ["DB_PORT"]),
            dbname=os.environ["DB_NAME"],
            user=os.environ["DB_USER"],
            password=os.environ["DB_PASSWORD"],
            connect_timeout=5
        ) as conn:
            with conn.cursor() as cur:
                cur.execute("SELECT current_database(), current_user")
                database, user = cur.fetchone()

        return {
            "status": "ok",
            "database": database,
            "user": user
        }

    except Exception:
        raise HTTPException(
            status_code=503,
            detail="Database connection unavailable"
        )
@app.get("/", include_in_schema=False)
def index():
    return FileResponse("/app/app/static/index.html")
