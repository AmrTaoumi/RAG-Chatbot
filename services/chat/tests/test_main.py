from unittest.mock import MagicMock

import httpx
import psycopg
import pytest
from fastapi.testclient import TestClient

import limits
import main
from prompt import FALLBACK_ANSWER
from tests.fake_snippets import FAKE_SNIPPETS
from tests.tokens import TEST_KEY, bearer, make_token

# every /chat call needs a database, so all tests here use the fake one
pytestmark = pytest.mark.usefixtures("db")
main.app.state.public_key = TEST_KEY.public_key()

client = TestClient(main.app, headers=bearer(make_token()))
anonymous = TestClient(main.app)


@pytest.fixture
def published(monkeypatch):
    calls = []
    monkeypatch.setattr(main, "publish_answer_generated", lambda *a: calls.append(a))
    return calls


@pytest.mark.parametrize("connected, state", [(True, "connected"), (False, "reconnecting")])
def test_health_is_200_when_the_database_is_up(monkeypatch, connected, state):
    monkeypatch.setattr(main, "database_ok", lambda: True)
    monkeypatch.setattr(main.consumer, "connected", connected)
    r = client.get("/health")
    assert r.status_code == 200
    assert r.json() == {"status": "ok", "database": "ok", "consumer": state}


def test_health_is_503_when_the_database_is_down(monkeypatch):
    monkeypatch.setattr(main, "database_ok", lambda: False)
    monkeypatch.setattr(main.consumer, "connected", True)
    r = client.get("/health")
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


def test_chat_returns_answer_and_citations(monkeypatch, published):
    monkeypatch.setattr(main, "search", lambda q, cid: FAKE_SNIPPETS)
    monkeypatch.setattr(main, "ask", lambda messages: "Zero marks [1][7].")
    r = client.post("/chat", json={"question": "What if I miss an exam?"})
    assert r.status_code == 200
    body = r.json()
    assert body["answer"] == "Zero marks [1]."
    assert body["citations"] == [
        {"title": FAKE_SNIPPETS[0]["title"], "url": FAKE_SNIPPETS[0]["url"], "page": FAKE_SNIPPETS[0]["page"]}
    ]
    assert len(published) == 1


def test_no_snippets_gives_fallback_without_calling_llm(monkeypatch, published):
    monkeypatch.setattr(main, "search", lambda q, cid: [])

    def fail(messages):
        raise AssertionError("LLM should not be called")

    monkeypatch.setattr(main, "ask", fail)
    r = client.post("/chat", json={"question": "anything"})
    body = r.json()
    assert body["answer"] == FALLBACK_ANSWER
    assert body["citations"] == []


def test_retrieval_down_returns_503(monkeypatch, published):
    def down(q, cid):
        raise httpx.ConnectError("refused")

    monkeypatch.setattr(main, "search", down)
    r = client.post("/chat", json={"question": "anything"})
    assert r.status_code == 503
    assert published == []


def test_llm_error_returns_502(monkeypatch, published):
    monkeypatch.setattr(main, "search", lambda q, cid: FAKE_SNIPPETS)

    def broken(messages):
        raise RuntimeError("OpenRouter error 500")

    monkeypatch.setattr(main, "ask", broken)
    r = client.post("/chat", json={"question": "anything"})
    assert r.status_code == 502


def test_chat_without_token_is_401(published):
    r = anonymous.post("/chat", json={"question": "anything"})
    assert r.status_code == 401
    assert published == []


def test_chat_with_bad_token_is_401(published):
    r = anonymous.post("/chat", json={"question": "anything"}, headers=bearer("not-a-jwt"))
    assert r.status_code == 401
    assert published == []


def test_empty_question_rejected():
    assert client.post("/chat", json={"question": ""}).status_code == 422


def test_low_score_gives_fallback_without_calling_llm(monkeypatch, published):
    low = [dict(FAKE_SNIPPETS[0], score=main.SCORE_THRESHOLD - 0.1)]
    monkeypatch.setattr(main, "search", lambda q, cid: low)

    def fail(messages):
        raise AssertionError("LLM should not be called")

    monkeypatch.setattr(main, "ask", fail)
    r = client.post("/chat", json={"question": "where is the library?"})
    body = r.json()
    assert body["answer"] == FALLBACK_ANSWER
    assert body["citations"] == []
    assert len(published) == 1


def test_score_at_threshold_calls_llm(monkeypatch, published):
    exact = [dict(FAKE_SNIPPETS[0], score=main.SCORE_THRESHOLD)]
    monkeypatch.setattr(main, "search", lambda q, cid: exact)
    monkeypatch.setattr(main, "ask", lambda messages: "Zero marks [1].")
    r = client.post("/chat", json={"question": "late penalty?"})
    assert r.json()["citations"] != []


def test_index_serves_the_demo_page():
    r = client.get("/")
    assert r.status_code == 200
    assert "text/html" in r.headers["content-type"]
    assert "MARP Guide" in r.text


def test_static_css_and_js_are_served():
    assert client.get("/static/style.css").status_code == 200
    assert client.get("/static/app.js").status_code == 200


def test_top_k_defaults_to_15():
    assert main.read_top_k(None) == 15
    assert main.read_top_k("") == 15


def test_top_k_is_read_from_the_setting():
    assert main.read_top_k("8") == 8


@pytest.mark.parametrize("value", ["0", "21"])
def test_top_k_outside_what_retrieval_accepts_is_refused(value):
    with pytest.raises(RuntimeError, match="between 1 and 20"):
        main.read_top_k(value)


def test_tier2_settings_default_to_the_design():
    assert main.CACHE_SIMILARITY == 0.92
    assert main.CACHE_TTL_HOURS == 24
    assert limits.USER_LIMIT_PER_MINUTE == 5
    assert limits.LLM_LIMIT_PER_MINUTE == 15
    assert limits.LLM_LIMIT_PER_DAY == 45


def test_cache_similarity_defaults_and_is_read_from_the_setting():
    assert main.read_similarity(None) == 0.92
    assert main.read_similarity("") == 0.92
    assert main.read_similarity("0.85") == 0.85
    assert main.read_similarity("1") == 1


@pytest.mark.parametrize("value", ["0", "-0.5", "1.01"])
def test_cache_similarity_outside_0_to_1_is_refused(value):
    with pytest.raises(RuntimeError, match="CACHE_SIMILARITY must be above 0 and at most 1"):
        main.read_similarity(value)


def test_limit_defaults_and_is_read_from_the_setting():
    assert main.read_positive_int("LLM_LIMIT_PER_DAY", None, 45) == 45
    assert main.read_positive_int("LLM_LIMIT_PER_DAY", "", 45) == 45
    assert main.read_positive_int("LLM_LIMIT_PER_DAY", "30", 45) == 30


@pytest.mark.parametrize("value", ["0", "-1"])
def test_limit_below_1_is_refused(value):
    with pytest.raises(RuntimeError, match="USER_LIMIT_PER_MINUTE must be at least 1"):
        main.read_positive_int("USER_LIMIT_PER_MINUTE", value, 5)


def test_answer_generated_goes_through_the_shared_publisher(monkeypatch):
    sent = []
    monkeypatch.setattr(main.publisher, "publish", lambda key, body: sent.append((key, body)))
    main.publish_answer_generated("q", {"answer": "a", "citations": []}, "cid", "u1", "c1", False)
    assert sent[0][0] == "answer.generated"
    assert '"correlationId": "cid"' in sent[0][1]


def test_broker_failure_does_not_fail_the_answer(monkeypatch, caplog):
    def broken(key, body):
        raise OSError("broker down")

    monkeypatch.setattr(main.publisher, "publish", broken)
    main.publish_answer_generated("q", {"answer": "a", "citations": []}, "cid", "u1", "c1", False)
    assert "could not publish AnswerGenerated" in caplog.text
