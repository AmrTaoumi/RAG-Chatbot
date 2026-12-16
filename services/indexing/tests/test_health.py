from unittest.mock import MagicMock

import psycopg
import pytest
from fastapi.testclient import TestClient

import main


@pytest.mark.parametrize("connected, state", [(True, "connected"), (False, "reconnecting")])
def test_health_is_200_when_the_database_is_up(monkeypatch, connected, state):
    monkeypatch.setattr(main, "database_ok", lambda: True)
    monkeypatch.setattr(main.consumer, "connected", connected)
    r = TestClient(main.app).get("/health")
    assert r.status_code == 200
    assert r.json() == {"status": "ok", "database": "ok", "consumer": state}


def test_health_is_503_when_the_database_is_down(monkeypatch):
    monkeypatch.setattr(main, "database_ok", lambda: False)
    monkeypatch.setattr(main.consumer, "connected", True)
    r = TestClient(main.app).get("/health")
    assert r.status_code == 503
    assert r.json() == {"status": "unavailable", "database": "unavailable", "consumer": "connected"}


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
