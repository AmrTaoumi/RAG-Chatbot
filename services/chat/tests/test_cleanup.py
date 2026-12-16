import logging
import threading
from datetime import datetime, timezone
from unittest.mock import MagicMock

from fastapi.testclient import TestClient

import cleanup
import limits
import main
import store
from tests.fake_limits import MIDNIGHT, NOW
from tests.tokens import TEST_KEY


def test_old_windows_cutoff_is_one_day_before_now():
    conn = MagicMock()
    conn.execute.return_value.rowcount = 3
    assert limits.delete_old_windows(conn, NOW) == 3
    sql, (cutoff,) = conn.execute.call_args.args
    assert sql == "DELETE FROM rate_limits WHERE window_start < %s"
    assert cutoff == datetime.fromtimestamp(NOW - 86400, timezone.utc)
    # today's day window and the current minute both start after the cutoff, so they are kept
    assert cutoff < datetime.fromtimestamp(MIDNIGHT, timezone.utc)


def test_expired_cache_answers_are_deleted():
    conn = MagicMock()
    conn.execute.return_value.rowcount = 2
    assert store.delete_expired_cache(conn) == 2
    assert conn.execute.call_args.args == ("DELETE FROM semantic_cache WHERE expires_at < now()",)


def test_run_once_deletes_both_with_its_own_autocommit_connection(monkeypatch):
    monkeypatch.setenv("DATABASE_URL", "postgresql://test")
    connect = MagicMock()
    monkeypatch.setattr(cleanup.psycopg, "connect", connect)
    conn = connect.return_value.__enter__.return_value
    calls = []
    monkeypatch.setattr(cleanup.limits, "delete_old_windows", lambda c: calls.append(("windows", c)) or 4)
    monkeypatch.setattr(cleanup.store, "delete_expired_cache", lambda c: calls.append(("cache", c)) or 1)

    cleanup.run_once()

    assert connect.call_args.args == ("postgresql://test",)
    assert connect.call_args.kwargs["autocommit"] is True
    assert calls == [("windows", conn), ("cache", conn)]


def test_run_once_logs_a_db_error_instead_of_raising(monkeypatch, caplog):
    monkeypatch.setenv("DATABASE_URL", "postgresql://test")
    monkeypatch.setattr(cleanup.psycopg, "connect", MagicMock(side_effect=OSError("db down")))
    with caplog.at_level(logging.ERROR):
        cleanup.run_once()
    assert "cleanup failed" in caplog.text
    assert "db down" in caplog.text


def test_run_cleans_at_start_and_stops_when_asked(monkeypatch):
    stop = threading.Event()
    runs = []

    def run_once():
        runs.append(1)
        if len(runs) == 3:
            stop.set()

    monkeypatch.setattr(cleanup, "run_once", run_once)
    monkeypatch.setattr(cleanup, "INTERVAL", 0)
    cleanup.run(stop)
    assert len(runs) == 3


def test_run_waits_the_interval_between_cleanups(monkeypatch):
    stop = MagicMock()
    stop.wait.side_effect = [False, True]
    monkeypatch.setattr(cleanup, "run_once", lambda: None)
    monkeypatch.setattr(cleanup, "INTERVAL", 3600)
    cleanup.run(stop)
    assert [c.args for c in stop.wait.call_args_list] == [(3600,), (3600,)]


def test_startup_starts_cleanup_and_shutdown_stops_it(monkeypatch, cleanup_starts):
    monkeypatch.setenv("DATABASE_URL", "postgresql://test")
    monkeypatch.setattr(main.psycopg, "connect", MagicMock())
    monkeypatch.setattr(main.store, "ensure_tables", lambda conn: None)
    # the real test key, so tests that run after this one still accept their tokens
    monkeypatch.setattr(main, "load_public_key", lambda path: TEST_KEY.public_key())
    monkeypatch.setattr(main.embedder, "load_model", object)

    with TestClient(main.app):
        assert len(cleanup_starts) == 1
        assert not cleanup_starts[0].is_set()

    assert cleanup_starts[0].is_set()
