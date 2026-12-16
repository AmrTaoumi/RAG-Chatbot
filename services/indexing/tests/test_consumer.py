"""
on_message decides what happens to a message when handling it fails:
- bad data (unreadable, rejected by the database): log, ack, publish nothing, so it cannot block the queue
- anything else (database down, ...): not acked, the error goes up so the consumer reconnects and retries
On success it publishes ChunksIndexed (mandatory, confirmed), then acks.
"""

import json
from unittest.mock import MagicMock

import pika
import psycopg
import pytest

import consumer
import handler


def run(monkeypatch, error):
    def fail(body, conn):
        raise error

    monkeypatch.setattr(handler, "handle_extracted", fail)
    channel, method = MagicMock(), MagicMock()
    consumer.on_message(channel, method, b"{}", MagicMock())
    return channel, method


@pytest.mark.parametrize(
    "error",
    [
        handler.Unreadable("bad message"),
        psycopg.DataError("PostgreSQL text fields cannot contain NUL (0x00) bytes"),
        psycopg.IntegrityError("duplicate key value violates unique constraint"),
    ],
)
def test_bad_data_is_acked_and_nothing_is_published(monkeypatch, error):
    channel, method = run(monkeypatch, error)

    channel.basic_ack.assert_called_once_with(delivery_tag=method.delivery_tag)
    channel.basic_publish.assert_not_called()


def test_database_outage_is_not_acked_so_it_is_retried(monkeypatch):
    channel, method = MagicMock(), MagicMock()
    monkeypatch.setattr(handler, "handle_extracted", MagicMock(side_effect=psycopg.OperationalError("down")))

    with pytest.raises(psycopg.OperationalError):
        consumer.on_message(channel, method, b"{}", MagicMock())

    channel.basic_ack.assert_not_called()


EVENT = {"eventType": "ChunksIndexed", "correlationId": "c", "payload": {"doc_id": "d", "chunk_count": 3}}


def delivery():
    method = MagicMock()
    method.delivery_tag = 7
    return method


def test_setup_declares_both_queues_with_their_bindings():
    channel = MagicMock()

    consumer.setup(channel)

    channel.exchange_declare.assert_called_once_with(exchange="rag.topic", exchange_type="topic", durable=True)
    declared = [c.kwargs for c in channel.queue_declare.call_args_list]
    assert declared == [
        {"queue": "indexing.documents", "durable": True},
        {"queue": "chat.chunks-indexed", "durable": True},
    ]
    bound = [c.kwargs for c in channel.queue_bind.call_args_list]
    assert bound == [
        {"queue": "indexing.documents", "exchange": "rag.topic", "routing_key": "document.extracted"},
        {"queue": "chat.chunks-indexed", "exchange": "rag.topic", "routing_key": "chunks.indexed"},
    ]
    channel.confirm_delivery.assert_called_once()
    channel.basic_qos.assert_called_once_with(prefetch_count=1)


def test_on_message_publishes_chunks_indexed_and_then_acks(monkeypatch):
    channel = MagicMock()
    conn = MagicMock()
    seen = []
    monkeypatch.setattr(handler, "handle_extracted", lambda body, c: seen.append((body, c)) or EVENT)

    consumer.on_message(channel, delivery(), b"the body", conn)

    assert seen == [(b"the body", conn)]
    call = channel.basic_publish.call_args.kwargs
    assert call["exchange"] == "rag.topic"
    assert call["routing_key"] == "chunks.indexed"
    assert call["mandatory"] is True
    assert call["properties"].delivery_mode == 2
    assert call["properties"].content_type == "application/json"
    assert json.loads(call["body"]) == EVENT
    channel.basic_ack.assert_called_once_with(delivery_tag=7)
    assert [c[0] for c in channel.method_calls] == ["basic_publish", "basic_ack"]


@pytest.mark.parametrize("error", [pika.exceptions.UnroutableError([]), pika.exceptions.NackError([])])
def test_unconfirmed_event_leaves_the_message_unacked(monkeypatch, error):
    channel = MagicMock()
    channel.basic_publish.side_effect = error
    monkeypatch.setattr(handler, "handle_extracted", lambda body, c: EVENT)

    with pytest.raises(type(error)):
        consumer.on_message(channel, delivery(), b"x", MagicMock())

    channel.basic_ack.assert_not_called()
