import importlib
import json
from unittest.mock import MagicMock

import pika
import psycopg
import pytest

import consumer

EVENT = {"eventType": "ChunksIndexed", "correlationId": "c", "payload": {"doc_id": "d", "chunk_count": 3}}


def delivery():
    method = MagicMock()
    method.delivery_tag = 7
    return method


def test_setup_binds_chat_queue_to_chunks_indexed():
    channel = MagicMock()

    consumer.setup(channel)

    channel.exchange_declare.assert_called_once_with(exchange="rag.topic", exchange_type="topic", durable=True)
    channel.queue_declare.assert_called_once_with(queue="chat.chunks-indexed", durable=True)
    channel.queue_bind.assert_called_once_with(
        queue="chat.chunks-indexed", exchange="rag.topic", routing_key="chunks.indexed"
    )
    channel.basic_qos.assert_called_once_with(prefetch_count=1)


def test_on_message_clears_the_cache_and_then_acks(monkeypatch, caplog):
    channel = MagicMock()
    conn = MagicMock()
    cleared = []
    monkeypatch.setattr(consumer.store, "clear_cache", lambda c: cleared.append(c) or 2)

    with caplog.at_level("INFO"):
        consumer.on_message(channel, delivery(), json.dumps(EVENT).encode(), conn)

    assert cleared == [conn]
    channel.basic_ack.assert_called_once_with(delivery_tag=7)
    assert "cleared 2 cached answers" in caplog.text
    assert "doc_id=d correlationId=c" in caplog.text


def test_on_message_clears_before_it_acks(monkeypatch):
    order = []
    channel = MagicMock()
    channel.basic_ack.side_effect = lambda **kw: order.append("ack")
    monkeypatch.setattr(consumer.store, "clear_cache", lambda c: order.append("clear") or 0)

    consumer.on_message(channel, delivery(), json.dumps(EVENT).encode(), MagicMock())

    # acking first could lose the clear if chat stopped in between
    assert order == ["clear", "ack"]


def test_on_message_schedules_a_second_clear(monkeypatch, caplog):
    channel = MagicMock()
    conn = MagicMock()
    cleared = []
    monkeypatch.setattr(consumer.store, "clear_cache", lambda c: cleared.append(c) or 1)

    consumer.on_message(channel, delivery(), json.dumps(EVENT).encode(), conn)

    delay, callback = channel.connection.call_later.call_args.args
    assert delay == consumer.RECLEAR_DELAY
    assert cleared == [conn]

    with caplog.at_level("INFO"):
        callback()

    assert cleared == [conn, conn]
    assert "second clear removed 1 cached answers" in caplog.text


@pytest.mark.parametrize("body", [b"not json", b"{}", b'{"payload": null}', b"[]"])
def test_unreadable_message_still_clears_the_cache(monkeypatch, caplog, body):
    channel = MagicMock()
    cleared = []
    monkeypatch.setattr(consumer.store, "clear_cache", lambda c: cleared.append(c) or 0)

    with caplog.at_level("INFO"):
        consumer.on_message(channel, delivery(), body, MagicMock())

    # a needless clear is cheaper than a stale answer
    assert len(cleared) == 1
    channel.basic_ack.assert_called_once_with(delivery_tag=7)
    assert "unreadable message" in caplog.text


def test_database_error_leaves_the_message_unacked(monkeypatch):
    def down(conn):
        raise psycopg.OperationalError("connection refused")

    channel = MagicMock()
    monkeypatch.setattr(consumer.store, "clear_cache", down)

    with pytest.raises(psycopg.OperationalError):
        consumer.on_message(channel, delivery(), json.dumps(EVENT).encode(), MagicMock())

    channel.basic_ack.assert_not_called()
    channel.connection.call_later.assert_not_called()


def test_consume_sets_up_the_channel_and_waits_for_messages(monkeypatch):
    conn = MagicMock()
    conn.__enter__.return_value = conn
    connection = MagicMock()
    channel = connection.channel.return_value
    connects = []
    monkeypatch.setattr(psycopg, "connect", lambda *a, **kw: connects.append((a, kw)) or conn)
    monkeypatch.setattr(pika, "BlockingConnection", lambda params: connection)
    handled = []
    monkeypatch.setattr(consumer, "on_message", lambda *args: handled.append(args))

    consumer.consume("amqp://x", "postgresql://x")

    assert connects == [(("postgresql://x",), {"autocommit": True, "connect_timeout": 10})]
    channel.queue_bind.assert_called_once()
    kwargs = channel.basic_consume.call_args.kwargs
    assert kwargs["queue"] == "chat.chunks-indexed"
    kwargs["on_message_callback"]("ch", "method", "props", b"body")
    assert handled == [("ch", "method", b"body", conn)]
    channel.start_consuming.assert_called_once()
    connection.close.assert_called_once()


def test_consume_is_connected_only_while_listening(monkeypatch):
    conn = MagicMock()
    conn.__enter__.return_value = conn
    connection = MagicMock()
    seen = []
    connection.channel.return_value.start_consuming.side_effect = lambda: seen.append(consumer.connected)
    monkeypatch.setattr(psycopg, "connect", lambda *a, **kw: conn)
    monkeypatch.setattr(pika, "BlockingConnection", lambda params: connection)

    consumer.consume("amqp://x", "postgresql://x")

    assert seen == [True]
    assert consumer.connected is False


def test_consume_is_not_connected_after_a_failure(monkeypatch):
    conn = MagicMock()
    conn.__enter__.return_value = conn
    connection = MagicMock()
    connection.channel.return_value.start_consuming.side_effect = pika.exceptions.AMQPConnectionError("lost")
    monkeypatch.setattr(psycopg, "connect", lambda *a, **kw: conn)
    monkeypatch.setattr(pika, "BlockingConnection", lambda params: connection)

    with pytest.raises(pika.exceptions.AMQPConnectionError):
        consumer.consume("amqp://x", "postgresql://x")

    assert consumer.connected is False


def test_run_retries_after_a_failure(monkeypatch):
    calls = []

    def consume(rabbitmq_url, database_url):
        calls.append((rabbitmq_url, database_url))
        if len(calls) == 1:
            raise pika.exceptions.AMQPConnectionError("refused")
        raise KeyboardInterrupt  # ends the loop

    sleeps = []
    monkeypatch.setenv("RABBITMQ_URL", "amqp://x")
    monkeypatch.setenv("DATABASE_URL", "postgresql://x")
    monkeypatch.setattr(consumer, "consume", consume)
    monkeypatch.setattr(consumer.time, "sleep", sleeps.append)

    with pytest.raises(KeyboardInterrupt):
        consumer.run()

    assert calls == [("amqp://x", "postgresql://x")] * 2
    assert sleeps == [consumer.RETRY_DELAY]


def test_start_runs_the_consumer_in_a_daemon_thread(monkeypatch):
    threads = []

    class FakeThread:
        def __init__(self, target, name, daemon):
            threads.append(self)
            self.target, self.name, self.daemon, self.started = target, name, daemon, False

        def start(self):
            self.started = True

    monkeypatch.setattr(consumer.threading, "Thread", FakeThread)

    consumer.start()

    assert len(threads) == 1
    assert threads[0].target is consumer.run
    assert threads[0].daemon is True
    assert threads[0].started is True


def test_reclear_delay_defaults_to_5_minutes(monkeypatch):
    monkeypatch.delenv("RECLEAR_DELAY", raising=False)
    assert importlib.reload(consumer).RECLEAR_DELAY == 300


def test_reclear_delay_read_from_env(monkeypatch):
    monkeypatch.setenv("RECLEAR_DELAY", "3600")
    try:
        assert importlib.reload(consumer).RECLEAR_DELAY == 3600
    finally:
        monkeypatch.delenv("RECLEAR_DELAY")
        importlib.reload(consumer)


@pytest.mark.parametrize("value", ["0", "-5"])
def test_reclear_delay_must_be_positive(monkeypatch, value):
    monkeypatch.setenv("RECLEAR_DELAY", value)
    try:
        with pytest.raises(RuntimeError, match="RECLEAR_DELAY must be at least 1"):
            importlib.reload(consumer)
    finally:
        monkeypatch.delenv("RECLEAR_DELAY")
        importlib.reload(consumer)
