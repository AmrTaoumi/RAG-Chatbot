import json
import logging
import os
import time

import httpx
import pika
import psycopg

import discovery
import fetcher

logger = logging.getLogger(__name__)

EXCHANGE = "rag.topic"
DISCOVERED_QUEUE = "ingestion.fetch"
DISCOVERED_KEY = "document.discovered"
FETCHED_QUEUE = "extraction.documents"
FETCHED_KEY = "document.fetched"

RETRY_DELAY = 5
# True while listening on the queue, False while reconnecting
connected = False


def setup(channel):
    channel.exchange_declare(exchange=EXCHANGE, exchange_type="topic", durable=True)
    for queue, key in ((DISCOVERED_QUEUE, DISCOVERED_KEY), (FETCHED_QUEUE, FETCHED_KEY)):
        channel.queue_declare(queue=queue, durable=True)
        channel.queue_bind(queue=queue, exchange=EXCHANGE, routing_key=key)
    channel.confirm_delivery()
    channel.basic_qos(prefetch_count=1)


def on_message(channel, method, body, client, user_agent, conn):
    try:
        event = fetcher.handle_discovered(body, client, user_agent, conn)
    except fetcher.Unreadable as e:
        logger.error("discarding message: %s", e)
        channel.basic_ack(delivery_tag=method.delivery_tag)
        return
    channel.basic_publish(
        exchange=EXCHANGE,
        routing_key=FETCHED_KEY,
        mandatory=True,
        body=json.dumps(event),
        properties=pika.BasicProperties(delivery_mode=2, content_type="application/json"),
    )
    channel.basic_ack(delivery_tag=method.delivery_tag)


def consume(rabbitmq_url, user_agent, database_url):
    global connected
    # autocommit so the dates are saved before DocumentFetched goes out
    with psycopg.connect(database_url, autocommit=True, connect_timeout=10) as conn:
        discovery.ensure_table(conn)
        connection = pika.BlockingConnection(pika.URLParameters(rabbitmq_url))
        try:
            channel = connection.channel()
            setup(channel)
            with httpx.Client(headers={"User-Agent": user_agent}, follow_redirects=True, timeout=60) as client:
                channel.basic_consume(
                    queue=DISCOVERED_QUEUE,
                    on_message_callback=lambda ch, method, properties, body: on_message(
                        ch, method, body, client, user_agent, conn
                    ),
                )
                logger.info("waiting for DocumentDiscovered events on %s", DISCOVERED_QUEUE)
                connected = True
                channel.start_consuming()
        finally:
            connected = False
            if connection.is_open:
                connection.close()


def run():
    rabbitmq_url = os.environ["RABBITMQ_URL"]
    user_agent = os.environ["USER_AGENT"]
    database_url = os.environ["DATABASE_URL"]
    while True:
        try:
            consume(rabbitmq_url, user_agent, database_url)
        except Exception as e:
            logger.error("fetcher stopped, retrying in %ds: %r", RETRY_DELAY, e)
            time.sleep(RETRY_DELAY)
