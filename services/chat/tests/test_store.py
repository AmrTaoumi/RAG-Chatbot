from datetime import datetime, timedelta, timezone
from unittest.mock import MagicMock

import pytest
from fastapi.testclient import TestClient
from psycopg.types.json import Jsonb

import main
import store
from tests.tokens import TEST_KEY


def executed_sql(conn):
    return [call.args[0] for call in conn.execute.call_args_list]


def test_ensure_tables_creates_conversations_before_messages():
    conn = MagicMock()
    store.ensure_tables(conn)
    sql = executed_sql(conn)
    conversations = next(i for i, s in enumerate(sql) if "CREATE TABLE IF NOT EXISTS conversations" in s)
    messages = next(i for i, s in enumerate(sql) if "CREATE TABLE IF NOT EXISTS messages" in s)
    assert conversations < messages


def test_conversations_user_id_has_no_fk_to_auth_users():
    conn = MagicMock()
    store.ensure_tables(conn)
    conversations = next(s for s in executed_sql(conn) if "TABLE IF NOT EXISTS conversations" in s)
    assert "user_id    TEXT NOT NULL," in conversations
    assert "REFERENCES" not in conversations


def test_messages_cascade_with_their_conversation():
    conn = MagicMock()
    store.ensure_tables(conn)
    messages = next(s for s in executed_sql(conn) if "TABLE IF NOT EXISTS messages" in s)
    assert "REFERENCES conversations(id) ON DELETE CASCADE" in messages
    assert "CHECK (role IN ('user', 'assistant'))" in messages
    assert "citations       JSONB" in messages


def test_every_statement_is_safe_to_rerun():
    conn = MagicMock()
    store.ensure_tables(conn)
    assert all("IF NOT EXISTS" in s for s in executed_sql(conn))


def test_pgvector_is_enabled_before_the_semantic_cache():
    conn = MagicMock()
    store.ensure_tables(conn)
    sql = executed_sql(conn)
    extension = sql.index("CREATE EXTENSION IF NOT EXISTS vector")
    cache = next(i for i, s in enumerate(sql) if "CREATE TABLE IF NOT EXISTS semantic_cache" in s)
    assert extension < cache


def test_semantic_cache_stores_bge_small_embeddings_and_an_expiry():
    conn = MagicMock()
    store.ensure_tables(conn)
    cache = next(s for s in executed_sql(conn) if "TABLE IF NOT EXISTS semantic_cache" in s)
    assert "embedding  vector(384) NOT NULL" in cache  # bge-small has 384 dimensions, like chunks
    assert "citations  JSONB" in cache
    assert "expires_at TIMESTAMPTZ NOT NULL" in cache


def test_rate_limits_has_one_row_per_key_and_window():
    conn = MagicMock()
    store.ensure_tables(conn)
    limits = next(s for s in executed_sql(conn) if "TABLE IF NOT EXISTS rate_limits" in s)
    # the unique pair lets each count be one atomic upsert
    assert "PRIMARY KEY (key, window_start)" in limits
    assert "count        INTEGER NOT NULL" in limits


def test_startup_creates_tables(monkeypatch):
    monkeypatch.setenv("DATABASE_URL", "postgresql://test")
    connect = MagicMock()
    monkeypatch.setattr(main.psycopg, "connect", connect)
    calls = []
    monkeypatch.setattr(main.store, "ensure_tables", calls.append)
    key = object()
    monkeypatch.setattr(main, "load_public_key", lambda path: key)
    monkeypatch.setattr(main.embedder, "load_model", object)  # the real model is a download

    with TestClient(main.app):
        pass

    assert main.app.state.public_key is key

    assert connect.call_args.args == ("postgresql://test",)
    assert calls == [connect.return_value.__enter__.return_value]


def test_startup_starts_the_consumer_after_the_tables_exist(monkeypatch, consumer_starts):
    monkeypatch.setenv("DATABASE_URL", "postgresql://test")
    monkeypatch.setattr(main.psycopg, "connect", MagicMock())
    monkeypatch.setattr(main.store, "ensure_tables", lambda conn: consumer_starts.append("tables"))
    monkeypatch.setattr(main, "load_public_key", lambda path: TEST_KEY.public_key())
    monkeypatch.setattr(main.embedder, "load_model", object)

    with TestClient(main.app):
        pass

    assert consumer_starts == ["tables", "consumer"]


def test_clear_cache_deletes_every_row_and_returns_the_count():
    conn = MagicMock()
    conn.execute.return_value.rowcount = 3
    assert store.clear_cache(conn) == 3
    assert executed_sql(conn) == ["DELETE FROM semantic_cache"]


def test_create_conversation_saves_owner_and_short_title():
    conn = MagicMock()
    conversation_id = store.create_conversation(conn, "u123", "x" * 150)
    sql, values = conn.execute.call_args.args
    assert "INSERT INTO conversations" in sql
    assert values[0] == conversation_id
    assert values[1] == "u123"
    assert values[2] == "x" * store.TITLE_MAX


def test_conversation_belongs_to_checks_id_and_owner_together():
    conn = MagicMock()
    conn.execute.return_value.fetchone.return_value = None
    assert store.conversation_belongs_to(conn, "c1", "u123") is False
    sql, values = conn.execute.call_args.args
    assert "WHERE id = %s AND user_id = %s" in sql
    assert values == ("c1", "u123")

    conn.execute.return_value.fetchone.return_value = {"?column?": 1}
    assert store.conversation_belongs_to(conn, "c1", "u123") is True


def test_add_message_stores_citations_as_jsonb():
    conn = MagicMock()
    citations = [{"title": "Regs", "url": "https://example.ac.uk/r.pdf", "page": 3}]
    store.add_message(conn, "c1", "assistant", "answer", citations)
    sql, values = conn.execute.call_args.args
    assert "INSERT INTO messages" in sql
    assert values[1:4] == ("c1", "assistant", "answer")
    assert isinstance(values[4], Jsonb)
    assert values[4].obj == citations


def test_add_message_without_citations_stores_empty_list():
    conn = MagicMock()
    store.add_message(conn, "c1", "user", "question")
    assert conn.execute.call_args.args[1][4].obj == []


def test_list_conversations_only_the_users_own_newest_first():
    conn = MagicMock()
    store.list_conversations(conn, "u123")
    sql, values = conn.execute.call_args.args
    assert "WHERE user_id = %s" in sql
    assert "ORDER BY created_at DESC" in sql
    assert values == ("u123",)


def test_list_messages_in_the_order_they_were_saved():
    conn = MagicMock()
    store.list_messages(conn, "c1")
    sql, values = conn.execute.call_args.args
    assert "WHERE conversation_id = %s" in sql
    assert "ORDER BY created_at, role = 'assistant'" in sql
    assert values == ("c1",)


def test_listed_created_at_is_utc_with_a_z():
    conn = MagicMock()
    created = datetime(2026, 12, 3, 11, 0, 0, 123456, tzinfo=timezone(timedelta(hours=1)))
    conn.execute.return_value.fetchall.return_value = [{"id": "c1", "title": "t", "created_at": created}]
    assert store.list_conversations(conn, "u123") == [{"id": "c1", "title": "t", "created_at": "2026-12-03T10:00:00Z"}]

    conn.execute.return_value.fetchall.return_value = [
        {"role": "user", "content": "q", "citations": [], "created_at": created}
    ]
    assert store.list_messages(conn, "c1")[0]["created_at"] == "2026-12-03T10:00:00Z"


def test_delete_conversation_checks_id_and_owner_together():
    conn = MagicMock()
    conn.execute.return_value.fetchone.return_value = None
    assert store.delete_conversation(conn, "c1", "u123") is False
    sql, values = conn.execute.call_args.args
    assert "DELETE FROM conversations WHERE id = %s AND user_id = %s" in sql
    assert values == ("c1", "u123")

    conn.execute.return_value.fetchone.return_value = {"id": "c1"}
    assert store.delete_conversation(conn, "c1", "u123") is True


def cache_conn(row):
    conn = MagicMock()
    conn.execute.return_value.fetchone.return_value = row
    return conn


def cached_row(similarity):
    return {
        "question": "What if I miss an exam?",
        "answer": "Zero marks [1].",
        "citations": [{"title": "T", "url": "u", "page": 1}],
        "similarity": similarity,
    }


@pytest.mark.parametrize("similarity, hit", [(0.92, True), (0.9199, False), (0.99, True)])
def test_similarity_at_the_threshold(similarity, hit):
    result = store.find_cached_answer(cache_conn(cached_row(similarity)), [0.1] * 384, 0.92)
    assert (result is not None) is hit


def test_empty_cache_is_a_miss():
    assert store.find_cached_answer(cache_conn(None), [0.1] * 384, 0.92) is None


def test_expired_entries_are_not_looked_up():
    conn = cache_conn(cached_row(1.0))
    store.find_cached_answer(conn, [0.1] * 384, 0.92)
    assert "WHERE expires_at > now()" in conn.execute.call_args.args[0]


def test_saved_answer_expires_after_the_ttl():
    conn = MagicMock()
    store.save_cached_answer(conn, "q", [0.5, 0.25], {"answer": "Zero marks [1].", "citations": []}, 24)
    sql, params = conn.execute.call_args.args
    assert "now() + %s * interval '1 hour'" in sql
    assert params[2] == "[0.5,0.25]"
    assert params[-1] == 24
