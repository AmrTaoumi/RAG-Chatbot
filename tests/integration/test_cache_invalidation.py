"""T2-5: ChunksIndexed empties chat's semantic_cache."""

import time
import uuid

import pika

from helpers import EVENT_TIMEOUT, RABBITMQ_URL, make_event, new_document, publish

QUEUE = "chat.chunks-indexed"
# any 384 numbers work; only the delete is checked
EMBEDDING = "[" + ",".join(["0.05"] * 384) + "]"


def test_chat_queue_exists():
    connection = pika.BlockingConnection(pika.URLParameters(RABBITMQ_URL))
    try:
        # passive: fails if the queue is missing instead of creating it
        connection.channel().queue_declare(queue=QUEUE, passive=True)
    finally:
        connection.close()


def cache_rows(db, cache_id):
    return db.execute("SELECT count(*) FROM semantic_cache WHERE id = %s", (cache_id,)).fetchone()[0]


def test_chunks_indexed_empties_the_semantic_cache(db):
    cache_id = f"it-{uuid.uuid4()}"
    db.execute(
        "INSERT INTO semantic_cache (id, question, embedding, answer, expires_at) "
        "VALUES (%s, %s, %s, %s, now() + interval '1 hour')",
        (cache_id, "What happens if I submit late?", EMBEDDING, "A cached answer."),
    )
    try:
        assert cache_rows(db, cache_id) == 1
        doc = new_document("Cache Invalidation Test")
        publish(make_event("ChunksIndexed", {"doc_id": doc["doc_id"], "chunk_count": 1}), "chunks.indexed")

        deadline = time.monotonic() + EVENT_TIMEOUT
        while cache_rows(db, cache_id) and time.monotonic() < deadline:
            time.sleep(0.2)
        assert cache_rows(db, cache_id) == 0, f"chat did not clear semantic_cache within {EVENT_TIMEOUT}s"
    finally:
        db.execute("DELETE FROM semantic_cache WHERE id = %s", (cache_id,))
