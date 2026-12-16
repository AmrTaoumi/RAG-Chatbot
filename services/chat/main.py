import json
import logging
import os
import sys
import uuid
from contextlib import asynccontextmanager
from datetime import datetime, timezone
from pathlib import Path

import httpx
import pika
import psycopg
from cryptography.hazmat.primitives import serialization
from cryptography.hazmat.primitives.asymmetric import rsa
from fastapi import Depends, FastAPI, HTTPException, Response
from fastapi.responses import FileResponse, JSONResponse
from fastapi.staticfiles import StaticFiles
from psycopg.rows import dict_row
from pydantic import BaseModel, Field

import cleanup
import consumer
import embedder
import limits
import store
from auth import get_user_id
from cache_guard import same_details
from client import ask
from limits import LimitReached, read_positive_int
from prompt import FALLBACK_ANSWER, build_messages, build_response

logging.basicConfig(
    stream=sys.stdout,
    level=logging.INFO,
    format='{"time": "%(asctime)s", "level": "%(levelname)s", "message": "%(message)s"}',
)
logging.getLogger("httpx").setLevel(logging.WARNING)
logging.getLogger("pika").setLevel(logging.WARNING)
logger = logging.getLogger(__name__)

RETRIEVAL_URL = os.environ.get("RETRIEVAL_URL") or "http://retrieval:8000"


def read_top_k(value: str | None) -> int:
    # retrieval's /search accepts k from 1 to 20
    top_k = int(value or "15")
    if not 1 <= top_k <= 20:
        raise RuntimeError(f"TOP_K must be between 1 and 20, got {top_k}")
    return top_k


TOP_K = read_top_k(os.environ.get("TOP_K"))
EXCHANGE = "rag.topic"
ROUTING_KEY = "answer.generated"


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


STATIC_DIR = Path(__file__).parent / "static"

SCORE_THRESHOLD = float(os.environ.get("SCORE_THRESHOLD") or "0.58")


def read_similarity(value: str | None) -> float:
    # cosine similarity of two normalised question embeddings, 1 means the same question
    similarity = float(value or "0.92")
    if not 0 < similarity <= 1:
        raise RuntimeError(f"CACHE_SIMILARITY must be above 0 and at most 1, got {similarity}")
    return similarity


# Tier 2 settings, defaults from docs/features/design-tier2-rate-limit-cache.md
CACHE_SIMILARITY = read_similarity(os.environ.get("CACHE_SIMILARITY"))
CACHE_TTL_HOURS = read_positive_int("CACHE_TTL_HOURS", os.environ.get("CACHE_TTL_HOURS"), 24)

MIN_KEY_BITS = 2048


def load_public_key(path: str | None) -> rsa.RSAPublicKey:
    if not path:
        raise RuntimeError("JWT_PUBLIC_KEY_PATH is not set")
    try:
        with open(path, "rb") as f:
            key = serialization.load_pem_public_key(f.read())
    except OSError as e:
        raise RuntimeError(f"cannot read JWT public key at {path}: {e.strerror}") from e
    except ValueError as e:
        raise RuntimeError(f"JWT public key at {path} is not a valid PEM public key") from e
    if not isinstance(key, rsa.RSAPublicKey):
        raise RuntimeError(f"JWT public key at {path} is not an RSA key")
    if key.key_size < MIN_KEY_BITS:
        raise RuntimeError(f"JWT public key at {path} must be at least {MIN_KEY_BITS} bits")
    return key


@asynccontextmanager
async def lifespan(app):
    app.state.public_key = load_public_key(os.getenv("JWT_PUBLIC_KEY_PATH"))
    logger.info("JWT public key loaded")
    with psycopg.connect(os.environ["DATABASE_URL"], connect_timeout=10) as conn:
        store.ensure_tables(conn)
    logger.info("chat tables ready")
    # after ensure_tables, so rate_limits and semantic_cache exist; runs in its own thread
    app.state.cleanup_stop = cleanup.start()
    logger.info("cleanup started, every %ds", cleanup.INTERVAL)
    # loaded once here, not per request, because loading takes a few seconds
    app.state.embedding_model = embedder.load_model()
    logger.info("embedding model loaded")
    # after ensure_tables, so semantic_cache exists
    consumer.start()
    logger.info("ChunksIndexed consumer started")
    yield
    app.state.cleanup_stop.set()


def get_conn():
    with psycopg.connect(os.environ["DATABASE_URL"], row_factory=dict_row, connect_timeout=10) as conn:
        yield conn


app = FastAPI(lifespan=lifespan)


@app.exception_handler(psycopg.OperationalError)
def database_unavailable(request, error):
    logger.error("database unavailable error=%s", error)
    return JSONResponse(status_code=503, content={"detail": "database unavailable"})


app.mount("/static", StaticFiles(directory=STATIC_DIR), name="static")


class ChatRequest(BaseModel):
    question: str = Field(min_length=1)  # FastAPI returns 422 for an empty question
    conversation_id: str | None = None


def search(question, correlation_id):
    response = httpx.get(
        f"{RETRIEVAL_URL}/search",
        params={"q": question, "k": TOP_K},
        headers={"X-Correlation-ID": correlation_id},
        timeout=30,
    )
    response.raise_for_status()  # turns 4xx/5xx into an httpx.HTTPStatusError
    return response.json()["results"]


def embed(question):  # the same vector retrieval makes for this question
    return embedder.embed_question(app.state.embedding_model, question)


def publish_answer_generated(question, result, correlation_id, user_id, conversation_id, cached):
    event = {
        "eventType": "AnswerGenerated",
        "eventId": str(uuid.uuid4()),
        "timestamp": datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ"),
        "correlationId": correlation_id,
        "payload": {
            "question": question,
            "answer": result["answer"],
            "citations": result["citations"],
            "user_id": user_id,
            "conversation_id": conversation_id,
            "cached": cached,
        },
    }
    # the answer matters more than the event so a broker problem is logged, not raised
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
        logger.warning("could not publish AnswerGenerated correlationId=%s error=%s", correlation_id, e)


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


@app.get("/")
def index():
    return FileResponse(STATIC_DIR / "index.html")


def answer_question(question, correlation_id):
    """Find the sources and ask the LLM, or give the fallback when no source is close enough."""
    try:
        snippets = search(question, correlation_id)
    except httpx.HTTPError as e:
        logger.error("retrieval failed correlationId=%s error=%s", correlation_id, e)
        raise HTTPException(status_code=503, detail="retrieval unavailable")

    if not snippets or snippets[0]["score"] < SCORE_THRESHOLD:
        top_score = snippets[0]["score"] if snippets else None
        logger.info(
            "skipping LLM correlationId=%s top_score=%s threshold=%s",
            correlation_id,
            top_score,
            SCORE_THRESHOLD,
        )
        return {"answer": FALLBACK_ANSWER, "citations": []}

    messages = build_messages(question, snippets)
    try:
        answer = ask(messages)
    except LimitReached as e:
        logger.warning("LLM budget exhausted correlationId=%s retry_after=%d", correlation_id, e.retry_after)
        raise HTTPException(
            status_code=503,
            detail="LLM budget exhausted",
            headers={"Retry-After": str(e.retry_after)},
        )
    except (RuntimeError, ValueError) as e:
        logger.error("LLM failed correlationId=%s error=%s", correlation_id, e)
        raise HTTPException(status_code=502, detail="language model unavailable")
    return build_response(answer, snippets)


@app.post("/chat")
def chat(request: ChatRequest, user_id: str = Depends(get_user_id), conn=Depends(get_conn)):
    correlation_id = str(uuid.uuid4())
    logger.info("chat request correlationId=%s user_id=%s", correlation_id, user_id)

    # one user cannot use up the LLM budget for everyone else
    try:
        limits.count_user_request(user_id)
    except LimitReached as e:
        logger.warning("rate limit exceeded correlationId=%s retry_after=%d", correlation_id, e.retry_after)
        raise HTTPException(
            status_code=429,
            detail="rate limit exceeded",
            headers={"Retry-After": str(e.retry_after)},
        )

    # 1 a follow-up must be in one of the user's own conversations
    conversation_id = request.conversation_id
    if conversation_id is not None and not store.conversation_belongs_to(conn, conversation_id, user_id):
        raise not_found()

    # 2 answer from the cache when a similar question was answered before (Tier 2)
    embedding = embed(request.question)
    hit = store.find_cached_answer(conn, embedding, CACHE_SIMILARITY)
    # the embedding blurs numbers, negations and opposites, so a close question that differs in them is a miss
    cached = hit is not None and same_details(request.question, hit["question"])
    if cached:
        logger.info("cache hit correlationId=%s", correlation_id)
        result = {"answer": hit["answer"], "citations": hit["citations"]}
    else:
        # 3 otherwise find the sources and ask the LLM
        result = answer_question(request.question, correlation_id)
        # fallbacks are never cached, so the question gets a real answer once a matching document is indexed
        if result["answer"] != FALLBACK_ANSWER:
            store.save_cached_answer(conn, request.question, embedding, result, CACHE_TTL_HOURS)

    # 4 save the question and the answer, in the asking user's conversation even on a cache hit
    if conversation_id is None:
        conversation_id = store.create_conversation(conn, user_id, request.question)
    store.add_message(conn, conversation_id, "user", request.question)
    store.add_message(conn, conversation_id, "assistant", result["answer"], result["citations"])
    conn.commit()

    # 5 tell the rest of the system, then answer
    publish_answer_generated(request.question, result, correlation_id, user_id, conversation_id, cached)
    logger.info(
        "chat answered correlationId=%s conversation_id=%s citations=%d cached=%s",
        correlation_id,
        conversation_id,
        len(result["citations"]),
        cached,
    )
    return {**result, "conversation_id": conversation_id, "cached": cached}


def not_found():
    return HTTPException(status_code=404, detail="conversation not found")


@app.get("/conversations")
def list_my_conversations(user_id: str = Depends(get_user_id), conn=Depends(get_conn)):
    return {"conversations": store.list_conversations(conn, user_id)}


@app.get("/conversations/{conversation_id}/messages")
def get_my_messages(conversation_id: str, user_id: str = Depends(get_user_id), conn=Depends(get_conn)):
    if not store.conversation_belongs_to(conn, conversation_id, user_id):
        raise not_found()
    return {"conversation_id": conversation_id, "messages": store.list_messages(conn, conversation_id)}


@app.delete("/conversations/{conversation_id}", status_code=204)
def delete_my_conversation(conversation_id: str, user_id: str = Depends(get_user_id), conn=Depends(get_conn)):
    if not store.delete_conversation(conn, conversation_id, user_id):
        raise not_found()
    conn.commit()
    logger.info("conversation deleted conversation_id=%s user_id=%s", conversation_id, user_id)
