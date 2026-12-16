import logging
import os
import sys
import threading
from contextlib import asynccontextmanager

import psycopg
from fastapi import FastAPI, HTTPException, Response
from pydantic import BaseModel

import consumer
import discovery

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


class DiscoverResult(BaseModel):
    published: int


class Error(BaseModel):
    detail: str


app = FastAPI(
    title="Ingestion service",
    description="Scrapes the MARP index page, publishes DocumentDiscovered events and downloads the PDFs.",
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


@app.post(
    "/discover",
    response_model=DiscoverResult,
    summary="Scrape the MARP page and publish new PDFs",
    description="Publishes one DocumentDiscovered event per PDF not seen before. Runs synchronously.",
    responses={
        403: {"model": Error, "description": "robots.txt disallows the index page"},
        409: {"model": Error, "description": "another discovery run is in progress"},
    },
)
def discover():
    try:
        count = discovery.discover()
    except discovery.RobotsDisallowed as e:
        raise HTTPException(status_code=403, detail=str(e))
    except discovery.DiscoveryBusy as e:
        raise HTTPException(status_code=409, detail=str(e))
    return {"published": count}
