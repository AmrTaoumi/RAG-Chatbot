import json
import uuid
from unittest.mock import MagicMock

import psycopg
import pytest
from fastapi.testclient import TestClient

import main

client = TestClient(main.app)

ROW = ("d-p3-c0", "d", "Title", "http://u", 3, "text", 0.912345)


def fake_conn(rows):
    conn = MagicMock()
    conn.__enter__.return_value = conn
    conn.execute.return_value.fetchall.return_value = rows
    return conn


@pytest.fixture
def published(monkeypatch):
    calls = []
    monkeypatch.setattr(main, "publish_retrieval_completed", lambda *a: calls.append(a))
    return calls


@pytest.fixture
def database_up(monkeypatch):
    monkeypatch.setattr(main, "database_ok", lambda: True)


def test_health(database_up):
    r = client.get("/health")
    assert r.status_code == 200
    assert r.json() == {"status": "ok", "database": "ok"}


def test_health_is_503_when_the_database_is_down(monkeypatch):
    monkeypatch.setattr(main, "database_ok", lambda: False)
    r = client.get("/health")
    assert r.status_code == 503
    assert r.json() == {"status": "unavailable", "database": "unavailable"}


def test_database_ok_runs_select_1(monkeypatch):
    monkeypatch.setenv("DATABASE_URL", "postgresql://x")
    conn = MagicMock()
    conn.__enter__.return_value = conn
    monkeypatch.setattr(main.psycopg, "connect", lambda *a, **kw: conn)
    assert main.database_ok() is True
    conn.execute.assert_called_once_with("SELECT 1")


def test_database_ok_is_false_when_postgres_is_down(monkeypatch):
    monkeypatch.setenv("DATABASE_URL", "postgresql://x")

    def refuse(*a, **kw):
        raise psycopg.OperationalError("connection refused")

    monkeypatch.setattr(main.psycopg, "connect", refuse)
    assert main.database_ok() is False


def test_search_returns_contract_shape(monkeypatch, published):
    monkeypatch.setattr(main.psycopg, "connect", lambda *a, **kw: fake_conn([ROW]))
    r = client.get("/search", params={"q": "late"})
    assert r.status_code == 200
    assert r.json() == {
        "query": "late",
        "results": [
            {
                "chunk_id": "d-p3-c0",
                "doc_id": "d",
                "title": "Title",
                "url": "http://u",
                "page": 3,
                "text": "text",
                "score": 0.9123,
            }
        ],
    }


def test_search_uses_cosine_operator_and_k(monkeypatch, published):
    conn = fake_conn([])
    monkeypatch.setattr(main.psycopg, "connect", lambda *a, **kw: conn)
    client.get("/search", params={"q": "x", "k": 7})
    sql, params = conn.execute.call_args.args
    assert "<=>" in sql and "ORDER BY" in sql and "chunk_id" in sql
    assert params["k"] == 21


def test_search_raises_ef_search_above_rows_asked(monkeypatch, published):
    conn = fake_conn([])
    monkeypatch.setattr(main.psycopg, "connect", lambda *a, **kw: conn)
    client.get("/search", params={"q": "x", "k": 20})
    first_sql = conn.execute.call_args_list[0].args[0]
    assert first_sql == f"SET hnsw.ef_search = {main.EF_SEARCH}"
    assert main.EF_SEARCH >= 20 * 3


@pytest.mark.parametrize("params", [{}, {"q": ""}, {"q": "x", "k": 0}, {"q": "x", "k": 21}])
def test_search_rejects_bad_params(params):
    assert client.get("/search", params=params).status_code == 422


def test_correlation_id_passed_through(monkeypatch, published):
    monkeypatch.setattr(main.psycopg, "connect", lambda *a, **kw: fake_conn([]))
    client.get("/search", params={"q": "x"}, headers={"X-Correlation-ID": "abc"})
    assert published[0][3] == "abc"


def test_correlation_id_created_when_missing(monkeypatch, published):
    monkeypatch.setattr(main.psycopg, "connect", lambda *a, **kw: fake_conn([]))
    client.get("/search", params={"q": "x"})
    uuid.UUID(published[0][3])


def test_database_down_returns_503(monkeypatch, published):
    def boom(*a, **kw):
        raise psycopg.OperationalError("down")

    monkeypatch.setattr(main.psycopg, "connect", boom)
    r = client.get("/search", params={"q": "x"})
    assert r.status_code == 503
    assert r.json() == {"detail": "database unavailable"}
    assert published == []


def test_event_envelope(monkeypatch):
    channel = MagicMock()
    conn = MagicMock()
    conn.channel.return_value = channel
    monkeypatch.setattr(main.pika, "BlockingConnection", lambda *a, **kw: conn)
    results = [{"chunk_id": "c", "doc_id": "d", "title": "T", "url": "u", "page": 1, "text": "secret", "score": 0.5}]

    main.publish_retrieval_completed("q", 5, results, "cid")

    kw = channel.basic_publish.call_args.kwargs
    assert kw["exchange"] == "rag.topic" and kw["routing_key"] == "retrieval.completed"
    assert kw["properties"].delivery_mode == 2
    assert kw["properties"].content_type == "application/json"
    event = json.loads(kw["body"])
    assert event["eventType"] == "RetrievalCompleted"
    assert event["correlationId"] == "cid"
    uuid.UUID(event["eventId"])
    assert event["payload"]["query"] == "q" and event["payload"]["k"] == 5
    assert "text" not in event["payload"]["results"][0]
    conn.close.assert_not_called()  # kept open for reuse


def test_broker_failure_does_not_fail_search(monkeypatch):
    def boom(*a, **kw):
        raise RuntimeError("broker down")

    monkeypatch.setattr(main.pika, "BlockingConnection", boom)
    monkeypatch.setattr(main.psycopg, "connect", lambda *a, **kw: fake_conn([ROW]))
    assert client.get("/search", params={"q": "x"}).status_code == 200


def test_find_group():
    a = {"chunk_id": "abc-p3-c4", "doc_id": "abc", "page": 3, "merged": [4]}
    assert main.find_group({"chunk_id": "abc-p3-c5", "doc_id": "abc", "page": 3}, [a]) is a
    assert main.find_group({"chunk_id": "abc-p3-c3", "doc_id": "abc", "page": 3}, [a]) is a
    assert main.find_group({"chunk_id": "abc-p3-c6", "doc_id": "abc", "page": 3}, [a]) is None
    assert main.find_group({"chunk_id": "abc-p4-c5", "doc_id": "abc", "page": 4}, [a]) is None
    assert main.find_group({"chunk_id": "xyz-p3-c5", "doc_id": "xyz", "page": 3}, [a]) is None


def test_search_merges_neighbouring_chunks(monkeypatch, published):
    rows = [
        ("d-p3-c1", "d", "Title", "http://u", 3, "b", 0.9),
        ("d-p4-c0", "d", "Title", "http://u", 4, "c", 0.8),
        ("d-p3-c0", "d", "Title", "http://u", 3, "a", 0.7),  # neighbour of c1, joined in front of it
        ("d-p3-c5", "d", "Title", "http://u", 3, "x", 0.6),  # not a neighbour, and k is full
    ]
    monkeypatch.setattr(main.psycopg, "connect", lambda *a, **kw: fake_conn(rows))
    results = client.get("/search", params={"q": "x", "k": 2}).json()["results"]
    assert [r["chunk_id"] for r in results] == ["d-p3-c1", "d-p4-c0"]
    assert results[0]["text"] == "a b"
    assert "merged" not in results[0]


def test_retrieval_completed_publish_uses_short_broker_timeouts(monkeypatch):
    seen = []

    def connect(params):
        seen.append(params)
        return MagicMock()

    monkeypatch.setattr(main.pika, "BlockingConnection", connect)
    monkeypatch.setenv("RABBITMQ_URL", "amqp://guest:guest@localhost:5672/")

    main.publish_retrieval_completed("q", 5, [], "cid")

    params = seen[0]
    assert params.socket_timeout == main.SOCKET_TIMEOUT
    assert params.stack_timeout == main.STACK_TIMEOUT
    assert params.blocked_connection_timeout == main.BLOCKED_CONNECTION_TIMEOUT


def test_retrieval_completed_goes_through_the_shared_publisher(monkeypatch):
    sent = []
    monkeypatch.setattr(main.publisher, "publish", lambda key, body: sent.append((key, body)))
    main.publish_retrieval_completed("q", 3, [], "cid")
    assert sent[0][0] == "retrieval.completed"
    assert '"correlationId": "cid"' in sent[0][1]


def test_broker_failure_does_not_fail_the_search(monkeypatch, caplog):
    def broken(key, body):
        raise OSError("broker down")

    monkeypatch.setattr(main.publisher, "publish", broken)
    main.publish_retrieval_completed("q", 3, [], "cid")
    assert "could not publish RetrievalCompleted" in caplog.text
