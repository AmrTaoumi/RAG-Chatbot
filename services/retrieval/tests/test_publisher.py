import threading
from unittest.mock import MagicMock

import pytest
from pika.exceptions import AMQPConnectionError, StreamLostError

import publisher as publisher_module
from publisher import Publisher


def fake_connection():
    connection = MagicMock()
    connection.is_open = True
    connection.channel.return_value.is_open = True
    return connection


@pytest.fixture
def connections(monkeypatch):
    # one fake per connect
    made = []

    def connect(params):
        made.append(fake_connection())
        return made[-1]

    monkeypatch.setattr(publisher_module.pika, "BlockingConnection", connect)
    return made


def channel(connection):
    return connection.channel.return_value


def test_reuses_one_connection_across_publishes(connections):
    publisher = Publisher(lambda: "params", "rag.topic")
    publisher.publish("a.b", "{}")
    publisher.publish("a.b", "{}")
    assert len(connections) == 1
    assert channel(connections[0]).basic_publish.call_count == 2
    channel(connections[0]).exchange_declare.assert_called_once_with(
        exchange="rag.topic", exchange_type="topic", durable=True
    )


def test_publish_sends_body_to_the_exchange(connections):
    Publisher(lambda: "params", "rag.topic").publish("answer.generated", '{"x": 1}')
    kwargs = channel(connections[0]).basic_publish.call_args.kwargs
    assert kwargs["exchange"] == "rag.topic"
    assert kwargs["routing_key"] == "answer.generated"
    assert kwargs["body"] == '{"x": 1}'
    assert kwargs["properties"].delivery_mode == 2


def test_reconnects_once_when_the_reused_connection_fails(connections):
    publisher = Publisher(lambda: "params", "rag.topic")
    publisher.publish("a.b", "{}")
    channel(connections[0]).basic_publish.side_effect = StreamLostError("dropped")
    publisher.publish("a.b", "{}")
    assert len(connections) == 2
    connections[0].close.assert_called_once()
    channel(connections[1]).basic_publish.assert_called_once()


def test_reconnects_when_the_connection_was_closed(connections):
    publisher = Publisher(lambda: "params", "rag.topic")
    publisher.publish("a.b", "{}")
    connections[0].is_open = False
    publisher.publish("a.b", "{}")
    assert len(connections) == 2
    assert channel(connections[0]).basic_publish.call_count == 1


def test_failed_fresh_connect_is_not_retried(monkeypatch):
    attempts = []

    def refuse(params):
        attempts.append(params)
        raise AMQPConnectionError("refused")

    monkeypatch.setattr(publisher_module.pika, "BlockingConnection", refuse)
    with pytest.raises(AMQPConnectionError):
        Publisher(lambda: "params", "rag.topic").publish("a.b", "{}")
    assert len(attempts) == 1


def test_each_thread_gets_its_own_connection(connections):
    publisher = Publisher(lambda: "params", "rag.topic")
    publisher.publish("a.b", "{}")
    thread = threading.Thread(target=publisher.publish, args=("a.b", "{}"))
    thread.start()
    thread.join()
    assert len(connections) == 2


def test_close_ignores_errors_from_a_broken_connection(connections):
    publisher = Publisher(lambda: "params", "rag.topic")
    publisher.publish("a.b", "{}")
    connections[0].close.side_effect = OSError("broken pipe")
    publisher.close()
    assert publisher.open_channel() is None
