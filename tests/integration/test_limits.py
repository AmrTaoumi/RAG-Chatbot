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


@pytest.fixture
def limits(db, monkeypatch):
    """Chat's limits.py, loaded from its file because the services are not packages."""
    spec = importlib.util.spec_from_file_location("chat_limits", ROOT / "services/chat/limits.py")
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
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
