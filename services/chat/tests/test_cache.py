"""Semantic cache (Tier 2): a similar question is answered from the cache, without retrieval or the LLM."""

import time

import pytest
from fastapi.testclient import TestClient

import main
from prompt import FALLBACK_ANSWER
from tests.fake_snippets import FAKE_SNIPPETS
from tests.tokens import TEST_KEY, bearer, make_token

pytestmark = pytest.mark.usefixtures("db")
main.app.state.public_key = TEST_KEY.public_key()

client = TestClient(main.app, headers=bearer(make_token()))
other_client = TestClient(main.app, headers=bearer(make_token(sub="user-2")))
QUESTION = "What if I miss an exam?"


@pytest.fixture
def published(monkeypatch):
    calls = []
    monkeypatch.setattr(main, "publish_answer_generated", lambda *a: calls.append(a))
    return calls


@pytest.fixture
def llm(monkeypatch):
    """Retrieval and the LLM, counting their calls."""
    calls = {"search": 0, "ask": 0}

    def search(q, cid):
        calls["search"] += 1
        return FAKE_SNIPPETS

    def ask(messages):
        calls["ask"] += 1
        return "Zero marks [1]."

    monkeypatch.setattr(main, "search", search)
    monkeypatch.setattr(main, "ask", ask)
    return calls


def test_same_question_twice_calls_the_llm_once(llm, published):
    first = client.post("/chat", json={"question": QUESTION}).json()
    second = client.post("/chat", json={"question": QUESTION}).json()
    assert llm == {"search": 1, "ask": 1}
    assert (first["cached"], second["cached"]) == (False, True)
    assert (second["answer"], second["citations"]) == (first["answer"], first["citations"])
    # AnswerGenerated says whether the answer came from the cache
    assert [call[-1] for call in published] == [False, True]
    # the cached question is only for the guard, it is not sent back
    assert set(second) == {"answer", "citations", "conversation_id", "cached"}


def test_different_question_is_a_miss(llm, published):
    client.post("/chat", json={"question": QUESTION})
    r = client.post("/chat", json={"question": "How do I appeal a mark?"})
    assert r.json()["cached"] is False
    assert llm["ask"] == 2


def test_cache_hit_does_not_call_retrieval_and_is_fast(llm, monkeypatch, published):
    client.post("/chat", json={"question": QUESTION})

    def down(q, cid):
        raise AssertionError("retrieval should not be called on a cache hit")

    monkeypatch.setattr(main, "search", down)
    start = time.perf_counter()
    r = client.post("/chat", json={"question": QUESTION})
    assert time.perf_counter() - start < 0.5
    assert r.status_code == 200
    assert r.json()["cached"] is True


def test_hit_is_saved_in_the_asking_users_conversation(llm, db, published):
    client.post("/chat", json={"question": QUESTION})
    body = other_client.post("/chat", json={"question": QUESTION}).json()
    assert body["cached"] is True
    assert db.conversations[body["conversation_id"]]["user_id"] == "user-2"
    saved = [(m["role"], m["content"]) for m in db.messages if m["conversation_id"] == body["conversation_id"]]
    assert saved == [("user", QUESTION), ("assistant", body["answer"])]
    # the event carries the asking user's IDs, not the ones of the user whose answer was cached
    _question, _result, _cid, user_id, conversation_id, cached = published[-1]
    assert (user_id, conversation_id, cached) == ("user-2", body["conversation_id"], True)


def test_fallback_is_not_cached(monkeypatch, db, published):
    monkeypatch.setattr(main, "search", lambda q, cid: [])
    r = client.post("/chat", json={"question": QUESTION})
    assert r.json()["answer"] == FALLBACK_ANSWER
    assert db.cache == []


def test_answer_without_a_valid_citation_is_not_cached(monkeypatch, db, published):
    monkeypatch.setattr(main, "search", lambda q, cid: FAKE_SNIPPETS)
    monkeypatch.setattr(main, "ask", lambda messages: "No sources here.")
    r = client.post("/chat", json={"question": QUESTION})
    assert r.json()["answer"] == FALLBACK_ANSWER
    assert db.cache == []


def test_llm_error_is_not_cached(monkeypatch, db, published):
    monkeypatch.setattr(main, "search", lambda q, cid: FAKE_SNIPPETS)

    def broken(messages):
        raise RuntimeError("OpenRouter error 500")

    monkeypatch.setattr(main, "ask", broken)
    assert client.post("/chat", json={"question": QUESTION}).status_code == 502
    assert db.cache == []


def test_close_question_with_a_different_number_is_a_miss(llm, monkeypatch, published):
    # the same vector for every question, like two questions the embedding can't tell apart
    monkeypatch.setattr(main, "embed", lambda question: [1.0] + [0.0] * 383)
    client.post("/chat", json={"question": "What happens if I miss classes?"})
    r = client.post("/chat", json={"question": "What happens if I miss 5 classes?"})
    assert r.json()["cached"] is False
    assert llm["ask"] == 2


def test_close_question_with_the_same_details_is_a_hit(llm, monkeypatch, published):
    monkeypatch.setattr(main, "embed", lambda question: [1.0] + [0.0] * 383)
    client.post("/chat", json={"question": "What counts as plagiarism?"})
    r = client.post("/chat", json={"question": "What is considered plagiarism?"})
    assert r.json()["cached"] is True
    assert llm["ask"] == 1
