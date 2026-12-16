from types import SimpleNamespace

import httpx
import psycopg
import pytest
from fastapi.testclient import TestClient

import client
import limits
import main
from limits import LimitReached
from tests.fake_limits import MIDNIGHT, NOW
from tests.fake_snippets import FAKE_SNIPPETS
from tests.tokens import TEST_KEY, bearer, make_token

main.app.state.public_key = TEST_KEY.public_key()


@pytest.fixture
def llm(monkeypatch):
    """The LLM gives these status codes in order. Returns the list of calls it received."""
    monkeypatch.setenv("OPENROUTER_API_KEY", "test-key")
    monkeypatch.setattr(client.time, "sleep", lambda seconds: None)

    def replies(*statuses):
        calls = []

        def post(*args, **kwargs):
            status = statuses[len(calls)]
            calls.append(status)
            if status == 200:
                return httpx.Response(200, json={"choices": [{"message": {"content": "Zero marks [1]."}}]})
            return httpx.Response(status, json={"error": {"message": "busy"}})

        monkeypatch.setattr(client.httpx, "post", post)
        return calls

    return replies


def test_retry_after_is_the_seconds_left_in_the_window():
    assert limits.seconds_left(NOW, limits.MINUTE) == 55
    assert limits.seconds_left(NOW, limits.DAY) == 24 * 60 * 60 - 125


def test_retry_after_is_between_one_second_and_the_whole_window():
    assert limits.seconds_left(MIDNIGHT, limits.MINUTE) == 60
    assert limits.seconds_left(MIDNIGHT + 59, limits.MINUTE) == 1


def test_window_starts_at_the_minute_and_at_midnight():
    assert limits.window_start(NOW, limits.MINUTE) == MIDNIGHT + 120
    assert limits.window_start(NOW, limits.DAY) == MIDNIGHT


def test_every_attempt_is_counted_including_retries(limits_db, llm):
    calls = llm(503, 429, 200)
    assert client.ask([]) == "Zero marks [1]."
    assert len(calls) == 3
    assert limits_db.totals() == {"llm:minute": 3, "llm:day": 3}


def test_budget_running_out_mid_retry_stops_retrying(limits_db, llm, monkeypatch):
    monkeypatch.setattr(limits, "LLM_LIMIT_PER_MINUTE", 2)
    calls = llm(503, 503, 503, 503, 503)
    with pytest.raises(LimitReached):
        client.ask([])
    assert len(calls) == 2


def test_attempt_refused_by_the_minute_does_not_use_up_the_day(limits_db, monkeypatch):
    monkeypatch.setattr(limits, "LLM_LIMIT_PER_MINUTE", 1)
    limits.spend_llm_attempt()
    with pytest.raises(LimitReached):
        limits.spend_llm_attempt()
    assert limits_db.totals()["llm:day"] == 1


def test_a_new_minute_has_a_new_budget(limits_db, monkeypatch):
    monkeypatch.setattr(limits, "LLM_LIMIT_PER_MINUTE", 1)
    limits.spend_llm_attempt(NOW)
    limits.spend_llm_attempt(NOW + 60)


@pytest.mark.parametrize(
    "setting, retry_after",
    [("LLM_LIMIT_PER_MINUTE", "55"), ("LLM_LIMIT_PER_DAY", str(24 * 60 * 60 - 125))],
)
def test_chat_returns_503_when_the_budget_is_used_up(db, limits_db, llm, monkeypatch, setting, retry_after):
    monkeypatch.setattr(limits, setting, 1)
    monkeypatch.setattr(main, "search", lambda q, cid: FAKE_SNIPPETS)
    monkeypatch.setattr(main, "publish_answer_generated", lambda *args: None)
    calls = llm(200)
    user = TestClient(main.app, headers=bearer(make_token()))

    assert user.post("/chat", json={"question": "late penalty?"}).status_code == 200
    r = user.post("/chat", json={"question": "can I appeal?"})  # a different question, so not a cache hit

    assert r.status_code == 503
    assert r.json() == {"detail": "LLM budget exhausted"}
    assert r.headers["Retry-After"] == retry_after
    assert len(calls) == 1  # only the first question reached the LLM
    assert len(db.messages) == 2  # and the refused one saved nothing


def test_sixth_request_in_a_minute_is_429_and_other_users_are_not_affected(db, limits_db, monkeypatch):
    searches = []
    monkeypatch.setattr(main, "search", lambda q, cid: searches.append(q) or [])
    monkeypatch.setattr(main, "publish_answer_generated", lambda *args: None)
    alice = TestClient(main.app, headers=bearer(make_token(sub="alice")))
    bob = TestClient(main.app, headers=bearer(make_token(sub="bob")))

    for _ in range(5):
        assert alice.post("/chat", json={"question": "hi"}).status_code == 200
    r = alice.post("/chat", json={"question": "hi"})

    assert r.status_code == 429
    assert r.json() == {"detail": "rate limit exceeded"}
    assert r.headers["Retry-After"] == "55"
    assert len(searches) == 5  # the refused request stopped before retrieval
    assert bob.post("/chat", json={"question": "hi"}).status_code == 200


def test_user_can_ask_again_in_the_next_minute(db, limits_db, monkeypatch):
    monkeypatch.setattr(limits, "USER_LIMIT_PER_MINUTE", 1)
    monkeypatch.setattr(main, "search", lambda q, cid: [])
    monkeypatch.setattr(main, "publish_answer_generated", lambda *args: None)
    user = TestClient(main.app, headers=bearer(make_token()))

    assert user.post("/chat", json={"question": "hi"}).status_code == 200
    assert user.post("/chat", json={"question": "hi"}).status_code == 429
    monkeypatch.setattr(limits, "time", SimpleNamespace(time=lambda: NOW + 55))
    assert user.post("/chat", json={"question": "hi"}).status_code == 200


def test_request_without_a_token_is_401_and_not_counted(db, limits_db):
    assert TestClient(main.app).post("/chat", json={"question": "hi"}).status_code == 401
    assert limits_db.counts == {}


def test_database_down_is_503(monkeypatch):
    def refuse(*args, **kwargs):
        raise psycopg.OperationalError("connection refused")

    monkeypatch.setenv("DATABASE_URL", "postgresql://test")
    monkeypatch.setattr(psycopg, "connect", refuse)
    user = TestClient(main.app, headers=bearer(make_token()))
    r = user.post("/chat", json={"question": "hi"})

    assert r.status_code == 503
    assert r.json() == {"detail": "database unavailable"}
