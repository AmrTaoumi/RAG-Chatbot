import logging
import os
import sys
import threading
from contextlib import asynccontextmanager

import psycopg
from fastapi import FastAPI, Response

import consumer

logging.basicConfig(
    stream=sys.stdout,
    level=logging.INFO,
    format='{"time": "%(asctime)s", "level": "%(levelname)s", "message": "%(message)s"}',
)
logger = logging.getLogger(__name__)


@asynccontextmanager
async def lifespan(app):
    threading.Thread(target=consumer.run, daemon=True).start()
    yield


app = FastAPI(lifespan=lifespan)


def database_ok():
    try:
        with psycopg.connect(os.environ["DATABASE_URL"], connect_timeout=2) as conn:
            conn.execute("SELECT 1")
        return True
    except psycopg.Error:
        return False


@app.get("/health", summary="Health check: database and consumer")
def health(response: Response):
    # 503 only when Postgres is down; a reconnecting consumer still gets 200
    database = "ok" if database_ok() else "unavailable"
    if database != "ok":
        response.status_code = 503
    return {
        "status": "ok" if database == "ok" else "unavailable",
        "database": database,
        "consumer": "connected" if consumer.connected else "reconnecting",
    }
