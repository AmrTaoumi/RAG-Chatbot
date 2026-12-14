"""Chat's limits against the real Postgres: concurrent requests cannot share the last free slot."""

import importlib.util
import time
from concurrent.futures import ThreadPoolExecutor
from threading import Barrier

import httpx
import pytest

from helpers import CHAT_URL, DATABASE_URL, ROOT

# a day in the past, so the tests never touch the running chat's own budget
NOW = 1_700_006_400  # 2023-11-15 00:00:00 UTC
REQUESTS = 10


def load_chat_module(name):
    """One of chat's modules, loaded from its file because the services are not packages."""
    spec = importlib.util.spec_from_file_location(f"chat_{name}", ROOT / f"services/chat/{name}.py")
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


@pytest.fixture
def limits(db, monkeypatch):
    module = load_chat_module("limits")
    monkeypatch.setenv("DATABASE_URL", DATABASE_URL)
    old_rows = "DELETE FROM rate_limits WHERE window_start = to_timestamp(%s)"
    db.execute(old_rows, (NOW,))
    yield module
    db.execute(old_rows, (NOW,))


def count_passed(limits, attempt):
    """Runs attempt REQUESTS times at the same moment and counts how many got a slot."""
    start = Barrier(REQUESTS)

    def run(_):
        start.wait()
        try:
            attempt()
            return True
        except limits.LimitReached:
            return False

    with ThreadPoolExecutor(REQUESTS) as pool:
        return sum(pool.map(run, range(REQUESTS)))


def test_each_llm_attempt_adds_one_to_both_counters(db, limits):
    limits.spend_llm_attempt(NOW)
    limits.spend_llm_attempt(NOW)
    rows = db.execute("SELECT key, count FROM rate_limits WHERE window_start = to_timestamp(%s)", (NOW,)).fetchall()
    assert dict(rows) == {"llm:minute": 2, "llm:day": 2}


@pytest.mark.parametrize("setting", ["LLM_LIMIT_PER_MINUTE", "LLM_LIMIT_PER_DAY"])
def test_concurrent_attempts_cannot_share_the_last_llm_slot(limits, monkeypatch, setting):
    monkeypatch.setattr(limits, "LLM_LIMIT_PER_MINUTE", 100)
    monkeypatch.setattr(limits, "LLM_LIMIT_PER_DAY", 100)
    monkeypatch.setattr(limits, setting, 3)
    limits.spend_llm_attempt(NOW)
    limits.spend_llm_attempt(NOW)
    assert count_passed(limits, lambda: limits.spend_llm_attempt(NOW)) == 1


def test_concurrent_requests_cannot_share_a_users_last_slot(limits, monkeypatch):
    monkeypatch.setattr(limits, "USER_LIMIT_PER_MINUTE", 3)
    limits.count_user_request("integration", NOW)
    limits.count_user_request("integration", NOW)
    assert count_passed(limits, lambda: limits.count_user_request("integration", NOW)) == 1


def test_chat_returns_429_with_retry_after(user):
    # an unknown conversation is counted but answers 404, so the test uses no LLM budget
    def ask():
        return httpx.post(
            f"{CHAT_URL}/chat",
            json={"question": "hi", "conversation_id": "does-not-exist"},
            headers={"Authorization": f"Bearer {user['access_token']}"},
            timeout=30,
        )

    # start early in a minute, so all six requests fall in the same window
    if time.time() % 60 > 40:
        time.sleep(61 - time.time() % 60)
    assert [ask().status_code for _ in range(5)] == [404] * 5
    response = ask()
    assert response.status_code == 429
    assert response.json() == {"detail": "rate limit exceeded"}
    assert 1 <= int(response.headers["Retry-After"]) <= 60


def test_cleanup_deletes_only_rows_older_than_a_day(db, limits):
    # NOW is midnight, so its day window and its minute window both start at NOW
    starts = {"cleanup-test:25h": NOW - 25 * 3600, "cleanup-test:23h": NOW - 23 * 3600, "cleanup-test:now": NOW}
    for key, start in starts.items():
        db.execute(
            "INSERT INTO rate_limits (key, window_start, count) VALUES (%s, to_timestamp(%s), 1)",
            (key, start),
        )
    try:
        with limits.connect() as conn:
            # a minute and a bit later, inside the same day
            assert limits.delete_old_windows(conn, NOW + 65) >= 1
        rows = db.execute("SELECT key FROM rate_limits WHERE key LIKE 'cleanup-test:%'").fetchall()
        assert sorted(key for (key,) in rows) == ["cleanup-test:23h", "cleanup-test:now"]
    finally:
        db.execute("DELETE FROM rate_limits WHERE key LIKE 'cleanup-test:%'")


def test_cleanup_deletes_expired_cache_answers_only(db, empty_cache):
    store = load_chat_module("store")
    vector = "[" + ",".join(["0"] * 383 + ["1"]) + "]"
    for question, expires in [("expired", "now() - interval '1 minute'"), ("fresh", "now() + interval '1 hour'")]:
        db.execute(
            "INSERT INTO semantic_cache (id, question, embedding, answer, expires_at) "
            f"VALUES (%s, %s, %s::vector, 'answer', {expires})",
            (question, question, vector),
        )
    assert store.delete_expired_cache(db) == 1
    assert db.execute("SELECT question FROM semantic_cache").fetchall() == [("fresh",)]
    db.execute("DELETE FROM semantic_cache")
