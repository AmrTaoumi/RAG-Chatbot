import logging
import os
import sys
import threading
from contextlib import asynccontextmanager

import psycopg
from fastapi import FastAPI, HTTPException, Response
from pydantic import BaseModel

import consumer
import store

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


class Health(BaseModel):
    status: str
    database: str
    consumer: str


class Document(BaseModel):
    doc_id: str
    title: str
    url: str
    page_count: int
    extracted_at: str


class Error(BaseModel):
    detail: str


app = FastAPI(
    title="Extraction service",
    description="Extracts per-page text from fetched PDFs and stores it in Postgres.",
    lifespan=lifespan,
)


def database_ok():
    try:
        with psycopg.connect(os.environ["DATABASE_URL"], connect_timeout=2) as conn:
            conn.execute("SELECT 1")
        return True
    except psycopg.Error:
        return False


@app.get("/health", response_model=Health, summary="Health check: database and consumer")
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


@app.get(
    "/documents",
    response_model=list[Document],
    summary="List extracted documents",
    description="Returns an empty list when nothing has been extracted yet.",
    responses={503: {"model": Error, "description": "database unavailable"}},
)
def documents():
    try:
        with psycopg.connect(os.environ["DATABASE_URL"], autocommit=True, connect_timeout=10) as conn:
            # creating the table here too, so an empty database gives [] instead of an error
            store.ensure_table(conn)
            return store.list_documents(conn)
    except psycopg.OperationalError as e:
        logger.error("database unavailable: %s", e)
        raise HTTPException(status_code=503, detail="database unavailable")
