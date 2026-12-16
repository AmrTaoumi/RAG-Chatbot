"""
retrieval service. Its job is to take a user's question, find the most relevant pieces
of information in a database, and return them. It also sends an event to RabbitMQ to
let other services know that retrieval has finished

"""

import json
import logging
import os
import sys
import uuid
from datetime import datetime, timezone

import pika
import psycopg
from fastapi import FastAPI, Header, HTTPException, Query, Response
from sentence_transformers import SentenceTransformer

logging.basicConfig(
    stream=sys.stdout,
    level=logging.INFO,
    format='{"time": "%(asctime)s", "level": "%(levelname)s", "message": "%(message)s"}',
)
logger = logging.getLogger(__name__)

app = FastAPI()

MODEL_NAME = "BAAI/bge-small-en-v1.5"
QUERY_PREFIX = "Represent this sentence for searching relevant passages: "

model = SentenceTransformer(MODEL_NAME)


def embed(text):  # turns text into 384 numbers
    return model.encode(QUERY_PREFIX + text, normalize_embeddings=True).tolist()


SEARCH_SQL = """
    SELECT chunk_id, doc_id, title, url, page, text,
           1 - (embedding <=> %(v)s::vector) AS score
    FROM chunks
    ORDER BY embedding <=> %(v)s::vector, chunk_id
    LIMIT %(k)s
"""
MAX_MERGED = 3  # at most 3 neighbouring chunks (about 520 tokens) joined into one snippet
# the HNSW index looks at ef_search candidates (pgvector default 40), but the query asks for
# k * 3 rows, up to 60, so a lower value would silently return fewer rows than asked
EF_SEARCH = 100


def chunk_index(result):
    # chunk_id is "{doc_id}-p{page}-c{index}"
    return int(result["chunk_id"].rsplit("-c", 1)[1])


def find_group(result, picked):
    # the picked snippet this chunk sits directly before or after on the same page, or None
    for p in picked:
        if p["doc_id"] == result["doc_id"] and p["page"] == result["page"]:
            i = chunk_index(result)
            if i == min(p["merged"]) - 1 or i == max(p["merged"]) + 1:
                return p
    return None


def run_search(vector, k):  # finds the closest chunks in the database
    # pgvector accepts a vector written as text
    v = "[" + ",".join(str(x) for x in vector) + "]"
    with psycopg.connect(os.environ["DATABASE_URL"], connect_timeout=10) as conn:
        conn.execute(f"SET hnsw.ef_search = {EF_SEARCH}")
        rows = conn.execute(SEARCH_SQL, {"v": v, "k": k * 3}).fetchall()
    results = [
        {
            "chunk_id": r[0],
            "doc_id": r[1],
            "title": r[2],
            "url": r[3],
            "page": r[4],
            "text": r[5],
            "score": round(r[6], 4),
        }
        for r in rows
    ]

    # a neighbour of a picked chunk holds the previous or next part of the same page,
    # so it is joined onto that snippet instead of taking its own slot or being dropped
    picked = []
    for result in results:
        group = find_group(result, picked)
        if group is None:
            if len(picked) < k:
                result["merged"] = [chunk_index(result)]
                picked.append(result)
        elif len(group["merged"]) < MAX_MERGED:
            if chunk_index(result) < min(group["merged"]):
                group["text"] = result["text"] + " " + group["text"]
            else:
                group["text"] = group["text"] + " " + result["text"]
            group["merged"].append(chunk_index(result))
    for p in picked:
        del p["merged"]
    return picked


EXCHANGE = "rag.topic"
ROUTING_KEY = "retrieval.completed"


# short so a blocked broker drops the event, not the request
SOCKET_TIMEOUT = 2
STACK_TIMEOUT = 3
BLOCKED_CONNECTION_TIMEOUT = 2


def connection_parameters(url):
    params = pika.URLParameters(url)
    params.socket_timeout = SOCKET_TIMEOUT
    params.stack_timeout = STACK_TIMEOUT
    params.blocked_connection_timeout = BLOCKED_CONNECTION_TIMEOUT
    return params


def publish_retrieval_completed(query, k, results, correlation_id):
    event = {
        "eventType": "RetrievalCompleted",
        "eventId": str(uuid.uuid4()),
        "timestamp": datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ"),
        "correlationId": correlation_id,
        "payload": {
            "query": query,
            "k": k,
            "results": [
                {
                    "chunk_id": r["chunk_id"],
                    "doc_id": r["doc_id"],
                    "title": r["title"],
                    "url": r["url"],
                    "page": r["page"],
                    "score": r["score"],
                }
                for r in results
            ],
        },
    }
    # the search result matters more than the event, so a broker problem is logged, not raised
    try:
        connection = pika.BlockingConnection(connection_parameters(os.environ["RABBITMQ_URL"]))
        try:
            channel = connection.channel()
            channel.exchange_declare(exchange=EXCHANGE, exchange_type="topic", durable=True)
            channel.basic_publish(
                exchange=EXCHANGE,
                routing_key=ROUTING_KEY,
                body=json.dumps(event),
                properties=pika.BasicProperties(delivery_mode=2, content_type="application/json"),
            )
        finally:
            connection.close()
    except Exception as e:
        logger.warning("could not publish RetrievalCompleted: %s", e)


def database_ok():
    try:
        with psycopg.connect(os.environ["DATABASE_URL"], connect_timeout=2) as conn:
            conn.execute("SELECT 1")
        return True
    except psycopg.Error:
        return False


@app.get("/health", summary="Health check: database")
def health(response: Response):
    # 503 when Postgres is down so the compose healthcheck sees it
    database = "ok" if database_ok() else "unavailable"
    if database != "ok":
        response.status_code = 503
    return {"status": "ok" if database == "ok" else "unavailable", "database": database}


@app.get("/search")
def search(
    q: str = Query(..., min_length=1),
    k: int = Query(5, ge=1, le=20),
    x_correlation_id: str | None = Header(None),
):
    # chat sends its correlation ID; if it is missing, this search starts a new one
    correlation_id = x_correlation_id or str(uuid.uuid4())
    try:
        results = run_search(embed(q), k)
    except psycopg.Error as e:
        logger.error("database unavailable: %s", e)
        raise HTTPException(status_code=503, detail="database unavailable")
    publish_retrieval_completed(q, k, results, correlation_id)
    return {"query": q, "results": results}
