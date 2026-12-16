import json
import logging
import os
import threading
import time

import pika
import psycopg

import store

logger = logging.getLogger(__name__)

EXCHANGE = "rag.topic"
INDEXED_QUEUE = "chat.chunks-indexed"
INDEXED_KEY = "chunks.indexed"

RETRY_DELAY = 5
# True while listening on the queue, False while reconnecting
connected = False
# longer than the slowest chat request: 30 s retrieval + 5 LLM tries of 30 s + 15 s backoff = 195 s
RECLEAR_DELAY = int(os.environ.get("RECLEAR_DELAY") or 300)
if RECLEAR_DELAY < 1:
    raise RuntimeError(f"RECLEAR_DELAY must be at least 1, got {RECLEAR_DELAY}")


def setup(channel):
    channel.exchange_declare(exchange=EXCHANGE, exchange_type="topic", durable=True)
    channel.queue_declare(queue=INDEXED_QUEUE, durable=True)
    channel.queue_bind(queue=INDEXED_QUEUE, exchange=EXCHANGE, routing_key=INDEXED_KEY)
    channel.basic_qos(prefetch_count=1)


def describe(body):
    # only for the log; the cache is cleared either way
    try:
        event = json.loads(body)
        return f"doc_id={event['payload']['doc_id']} correlationId={event['correlationId']}"
    except (ValueError, KeyError, TypeError):
        return "unreadable message"


def on_message(channel, method, body, conn):
    # new chunks can make any cached answer stale, so drop them all.
    # Safe to repeat. A DB error skips the ack, so the message is retried.
    deleted = store.clear_cache(conn)
    logger.info("cleared %d cached answers after ChunksIndexed (%s)", deleted, describe(body))
    channel.basic_ack(delivery_tag=method.delivery_tag)
    # a request already waiting on the LLM can still save an answer built from the old chunks
    channel.connection.call_later(RECLEAR_DELAY, lambda: reclear(conn))


def reclear(conn):
    deleted = store.clear_cache(conn)
    logger.info("second clear removed %d cached answers", deleted)


def consume(rabbitmq_url, database_url):
    global connected
    with psycopg.connect(database_url, autocommit=True, connect_timeout=10) as conn:
        connection = pika.BlockingConnection(pika.URLParameters(rabbitmq_url))
        try:
            channel = connection.channel()
            setup(channel)
            channel.basic_consume(
                queue=INDEXED_QUEUE,
                on_message_callback=lambda ch, method, properties, body: on_message(ch, method, body, conn),
            )
            logger.info("waiting for ChunksIndexed events on %s", INDEXED_QUEUE)
            connected = True
            channel.start_consuming()
        finally:
            connected = False
            if connection.is_open:
                connection.close()


def run():
    rabbitmq_url = os.environ["RABBITMQ_URL"]
    database_url = os.environ["DATABASE_URL"]
    while True:
        try:
            consume(rabbitmq_url, database_url)
        except Exception as e:
            logger.error("consumer stopped, retrying in %ds: %r", RETRY_DELAY, e)
            time.sleep(RETRY_DELAY)


def start():
    threading.Thread(target=run, name="chunks-indexed-consumer", daemon=True).start()
