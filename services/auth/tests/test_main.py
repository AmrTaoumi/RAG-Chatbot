from unittest.mock import MagicMock

import psycopg
import pytest
from fastapi.testclient import TestClient

import main

client = TestClient(main.app)
ORIG_DATABASE_OK = main.database_ok

CHAT_ORIGIN = "http://localhost:8004"
OTHER_ORIGIN = "http://evil.example"


@pytest.fixture(autouse=True)
def database_up(monkeypatch):
    monkeypatch.setattr(main, "database_ok", lambda: True)


def test_health():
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
    assert ORIG_DATABASE_OK() is True
    conn.execute.assert_called_once_with("SELECT 1")


def test_database_ok_is_false_when_postgres_is_down(monkeypatch):
    monkeypatch.setenv("DATABASE_URL", "postgresql://x")

    def refuse(*a, **kw):
        raise psycopg.OperationalError("connection refused")

    monkeypatch.setattr(main.psycopg, "connect", refuse)
    assert ORIG_DATABASE_OK() is False


def test_parse_origins_splits_and_strips():
    raw = " http://localhost:8004 , http://127.0.0.1:8004/ ,,"
    assert main.parse_origins(raw) == ["http://localhost:8004", "http://127.0.0.1:8004"]


@pytest.mark.parametrize("raw", ["*", "http://localhost:8004,*", " * "])
def test_parse_origins_rejects_wildcard(raw):
    with pytest.raises(RuntimeError, match=r"\*"):
        main.parse_origins(raw)


@pytest.mark.parametrize("raw", [None, "", " , "])
def test_parse_origins_rejects_empty(raw):
    with pytest.raises(RuntimeError, match="not set"):
        main.parse_origins(raw)


@pytest.mark.parametrize("origin", ["http://localhost:8004", "http://127.0.0.1:8004"])
def test_allowed_origin_gets_cors_headers(origin):
    r = client.get("/health", headers={"Origin": origin})
    assert r.headers["access-control-allow-origin"] == origin
    assert r.headers["access-control-allow-credentials"] == "true"


def test_unlisted_origin_gets_no_allow_origin():
    r = client.get("/health", headers={"Origin": OTHER_ORIGIN})
    assert "access-control-allow-origin" not in r.headers


def test_preflight_from_chat_origin_succeeds():
    r = client.options(
        "/auth/login",
        headers={
            "Origin": CHAT_ORIGIN,
            "Access-Control-Request-Method": "POST",
            "Access-Control-Request-Headers": "authorization, content-type",
        },
    )
    assert r.status_code == 200
    assert r.headers["access-control-allow-origin"] == CHAT_ORIGIN
    assert r.headers["access-control-allow-credentials"] == "true"
    allowed = r.headers["access-control-allow-headers"].lower()
    assert "authorization" in allowed
    assert "content-type" in allowed


def test_preflight_from_unlisted_origin_rejected():
    r = client.options(
        "/auth/login",
        headers={"Origin": OTHER_ORIGIN, "Access-Control-Request-Method": "POST"},
    )
    assert r.status_code == 400
    assert "access-control-allow-origin" not in r.headers
