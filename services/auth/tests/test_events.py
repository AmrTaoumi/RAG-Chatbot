import json
import logging
import uuid
from datetime import datetime
from types import SimpleNamespace
from unittest.mock import MagicMock

import pytest

import events

USER_ID = "0b6f3c2e-1d4a-4f6b-9c8d-7e5a4b3c2d1e"


@pytest.fixture
def broker(monkeypatch):
    # fake connection that records what gets published
    fake = SimpleNamespace(channel=MagicMock(), connection=MagicMock(), params=[])
    fake.connection.channel.return_value = fake.channel

    def connect(params):
        fake.params.append(params)
        return fake.connection

    monkeypatch.setenv("RABBITMQ_URL", "amqp://user:pass@rabbitmq:5672/")
    monkeypatch.setattr(events.pika, "BlockingConnection", connect)
    return fake


def sent(broker):
    return broker.channel.basic_publish.call_args.kwargs


@pytest.mark.parametrize(
    "event_type, routing_key",
    [("UserLoggedIn", "user.logged_in"), ("UserLoggedOut", "user.logged_out")],
)
def test_event_is_published_on_rag_topic_with_the_standard_envelope(broker, event_type, routing_key):
    events.publish_user_event(event_type, USER_ID)

    broker.channel.exchange_declare.assert_called_once_with(
        exchange="rag.topic", exchange_type="topic", durable=True
    )
    kw = sent(broker)
    assert kw["exchange"] == "rag.topic"
    assert kw["routing_key"] == routing_key
    assert kw.get("mandatory", False) is False  # no consumer yet
    assert kw["properties"].delivery_mode == 2
    assert kw["properties"].content_type == "application/json"

    event = json.loads(kw["body"])
    assert set(event) == {"eventType", "eventId", "timestamp", "correlationId", "payload"}
    assert event["eventType"] == event_type
    assert event["payload"] == {"user_id": USER_ID}
    assert uuid.UUID(event["eventId"]).version == 4
    assert uuid.UUID(event["correlationId"]).version == 4
    datetime.strptime(event["timestamp"], "%Y-%m-%dT%H:%M:%SZ")
    broker.connection.close.assert_called_once()


def test_every_event_gets_new_ids():
    first = events.user_event("UserLoggedIn", USER_ID)
    second = events.user_event("UserLoggedIn", USER_ID)
    assert first["eventId"] != second["eventId"]
    assert first["correlationId"] != second["correlationId"]
    assert first["eventId"] != first["correlationId"]


def test_connection_uses_short_timeouts(broker):
    events.publish_user_event("UserLoggedIn", USER_ID)
    (params,) = broker.params
    assert params.host == "rabbitmq"
    assert params.socket_timeout == 2
    assert params.stack_timeout == 3
    assert params.blocked_connection_timeout == 2


def test_broker_down_is_logged_not_raised(monkeypatch, caplog):
    def broker_down(*args, **kwargs):
        raise events.pika.exceptions.AMQPConnectionError("broker down")

    monkeypatch.setenv("RABBITMQ_URL", "amqp://user:pass@rabbitmq:5672/")
    monkeypatch.setattr(events.pika, "BlockingConnection", broker_down)
    with caplog.at_level(logging.WARNING, logger="events"):
        events.publish_user_event("UserLoggedOut", USER_ID)
    assert "could not publish UserLoggedOut correlationId=" in caplog.text


def test_failed_publish_still_closes_the_connection(broker):
    broker.channel.basic_publish.side_effect = events.pika.exceptions.ConnectionClosed(320, "gone")
    events.publish_user_event("UserLoggedIn", USER_ID)
    broker.connection.close.assert_called_once()


def test_missing_rabbitmq_url_is_logged_not_raised(monkeypatch, caplog):
    monkeypatch.delenv("RABBITMQ_URL", raising=False)
    with caplog.at_level(logging.WARNING, logger="events"):
        events.publish_user_event("UserLoggedIn", USER_ID)
    assert "could not publish UserLoggedIn" in caplog.text
