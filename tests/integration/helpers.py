"""Helpers for the integration tests: where the stack is, events, schemas and docker compose."""

import hashlib
import json
import os
import subprocess
import time
import uuid
from datetime import datetime, timezone
from pathlib import Path

import pika
from jsonschema import Draft202012Validator, FormatChecker

ROOT = Path(__file__).resolve().parents[2]
SCHEMAS = Path(__file__).resolve().parent / "schemas"

# the stack started with docker-compose.test.yml, through its ports on the host
HOST = os.environ.get("STACK_HOST", "localhost")
INGESTION_URL = f"http://{HOST}:8001"
INDEXING_URL = f"http://{HOST}:8002"
RETRIEVAL_URL = f"http://{HOST}:8003"
CHAT_URL = f"http://{HOST}:8004"
EXTRACTION_URL = f"http://{HOST}:8005"
AUTH_URL = f"http://{HOST}:8006"
# ingestion's MARP_URL in docker-compose.test.yml; links found there start with this
STUB_MARP_URL = "http://stub-marp:8000/"
# the defaults match .env.example, which CI copies to .env
RABBITMQ_URL = os.environ.get("RABBITMQ_URL", f"amqp://guest:guest@{HOST}:5672/")
DATABASE_URL = os.environ.get("DATABASE_URL", f"postgresql://rag:rag@{HOST}:5432/rag")

COMPOSE = ["docker", "compose", "-f", str(ROOT / "docker-compose.yml"), "-f", str(ROOT / "docker-compose.test.yml")]

EXCHANGE = "rag.topic"
# how long to wait for an event; extraction and indexing take a few seconds, more on a slow CI runner
EVENT_TIMEOUT = 60
FALLBACK_ANSWER = "not certain / no source found"


def new_document(title):
    # a new URL for every test, so the doc_id (MD5 of the URL) is new too
    url = f"https://integration.test/{uuid.uuid4()}.pdf"
    return {"doc_id": hashlib.md5(url.encode()).hexdigest(), "url": url, "title": title}


def make_event(event_type, payload, correlation_id=None):
    return {
        "eventType": event_type,
        "eventId": str(uuid.uuid4()),
        "timestamp": datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ"),
        "correlationId": correlation_id or str(uuid.uuid4()),
        "payload": payload,
    }


def publish(event, routing_key):
    # like the services publish events that have a consumer: mandatory, persistent, with confirms
    connection = pika.BlockingConnection(pika.URLParameters(RABBITMQ_URL))
    try:
        channel = connection.channel()
        channel.confirm_delivery()
        channel.basic_publish(
            exchange=EXCHANGE,
            routing_key=routing_key,
            body=json.dumps(event),
            mandatory=True,
            properties=pika.BasicProperties(delivery_mode=2, content_type="application/json"),
        )
    finally:
        connection.close()


class EventListener:
    """A private queue on rag.topic. Start it before the action, so no event is missed."""

    def __init__(self, routing_keys):
        self.connection = pika.BlockingConnection(pika.URLParameters(RABBITMQ_URL))
        self.channel = self.connection.channel()
        self.channel.exchange_declare(exchange=EXCHANGE, exchange_type="topic", durable=True)
        self.queue = self.channel.queue_declare(queue="", exclusive=True).method.queue
        for key in routing_keys:
            self.channel.queue_bind(queue=self.queue, exchange=EXCHANGE, routing_key=key)
        self.received = []

    def wait_for(self, event_type, match, timeout=EVENT_TIMEOUT):
        # other tests' events can arrive on the same keys, so `match` picks this test's event
        deadline = time.monotonic() + timeout
        while True:
            for event in self.received:
                if event["eventType"] == event_type and match(event):
                    return event
            if time.monotonic() > deadline:
                seen = [event["eventType"] for event in self.received]
                raise AssertionError(f"no matching {event_type} within {timeout}s, received {seen}")
            method, _properties, body = self.channel.basic_get(queue=self.queue, auto_ack=True)
            if method is None:
                self.connection.sleep(0.2)
            else:
                self.received.append(json.loads(body))

    def close(self):
        if self.connection.is_open:
            self.connection.close()


def load_schema(path):
    return json.loads((SCHEMAS / path).read_text())


def validator(path):
    return Draft202012Validator(load_schema(path), format_checker=FormatChecker())


def check_event(event):
    validator("events/envelope.json").validate(event)
    validator(f"events/{event['eventType']}.json").validate(event["payload"])


def check_response(name, data):
    validator(f"http/{name}.json").validate(data)


def compose(*args):
    result = subprocess.run([*COMPOSE, *args], capture_output=True, text=True)
    if result.returncode != 0:
        raise RuntimeError(f"docker compose {' '.join(args)} failed: {result.stderr.strip()}")
    return result.stdout
