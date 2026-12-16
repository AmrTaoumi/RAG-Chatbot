import json
from unittest.mock import MagicMock

import httpx
import pytest
from fastapi.testclient import TestClient

import main
from prompt import FALLBACK_ANSWER
from tests.fake_snippets import FAKE_SNIPPETS
from tests.tokens import TEST_KEY, bearer, make_token

main.app.state.public_key = TEST_KEY.public_key()

alice = TestClient(main.app, headers=bearer(make_token(sub="alice")))
bob = TestClient(main.app, headers=bearer(make_token(sub="bob")))

CITATION = {"title": FAKE_SNIPPETS[0]["title"], "url": FAKE_SNIPPETS[0]["url"], "page": FAKE_SNIPPETS[0]["page"]}


@pytest.fixture
def published(monkeypatch, db):
    calls = []

    def publish(question, result, correlation_id, user_id, conversation_id, cached):
        # remember how many commits had happened when the event was sent
        calls.append({"user_id": user_id, "conversation_id": conversation_id, "commits": db.commits})

    monkeypatch.setattr(main, "publish_answer_generated", publish)
    return calls


@pytest.fixture
def answers(monkeypatch):
    monkeypatch.setattr(main, "search", lambda q, cid: FAKE_SNIPPETS)
    monkeypatch.setattr(main, "ask", lambda messages: "Zero marks [1].")


def ask(client, question, conversation_id=None):
    body = {"question": question}
    if conversation_id is not None:
        body["conversation_id"] = conversation_id
    return client.post("/chat", json=body)


# new conversation


def test_first_question_creates_a_conversation_owned_by_the_user(db, answers, published):
    r = ask(alice, "What if I miss an exam?")
    assert r.status_code == 200
    conversation_id = r.json()["conversation_id"]
    assert db.conversations[conversation_id] == {"user_id": "alice", "title": "What if I miss an exam?"}


def test_first_question_saves_the_question_and_the_answer(db, answers, published):
    conversation_id = ask(alice, "What if I miss an exam?").json()["conversation_id"]
    assert db.messages == [
        {"conversation_id": conversation_id, "role": "user", "content": "What if I miss an exam?", "citations": []},
        {
            "conversation_id": conversation_id,
            "role": "assistant",
            "content": "Zero marks [1].",
            "citations": [CITATION],
        },
    ]


def test_reply_still_has_answer_and_citations(answers, published):
    body = ask(alice, "What if I miss an exam?").json()
    assert body["answer"] == "Zero marks [1]."
    assert body["citations"] == [CITATION]


# follow-up


def test_follow_up_adds_two_messages_to_the_same_conversation(db, answers, published):
    conversation_id = ask(alice, "What if I miss an exam?").json()["conversation_id"]
    r = ask(alice, "And a resit?", conversation_id)
    assert r.status_code == 200
    assert r.json()["conversation_id"] == conversation_id
    assert len(db.conversations) == 1
    assert [(m["conversation_id"], m["role"]) for m in db.messages[2:]] == [
        (conversation_id, "user"),
        (conversation_id, "assistant"),
    ]


def test_each_new_question_without_id_starts_a_new_conversation(db, answers, published):
    first = ask(alice, "one").json()["conversation_id"]
    second = ask(alice, "two").json()["conversation_id"]
    assert first != second
    assert len(db.conversations) == 2


# isolation


def test_another_users_conversation_returns_404_and_saves_nothing(db, monkeypatch, published):
    db.conversations["alices-chat"] = {"user_id": "alice", "title": "mine"}

    def fail(*args):
        raise AssertionError("retrieval and the LLM should not be called")

    monkeypatch.setattr(main, "search", fail)
    monkeypatch.setattr(main, "ask", fail)
    r = ask(bob, "let me in", "alices-chat")
    assert r.status_code == 404
    assert db.messages == []
    assert published == []


def test_unknown_conversation_returns_the_same_404(db, answers, published):
    db.conversations["alices-chat"] = {"user_id": "alice", "title": "mine"}
    someone_elses = ask(bob, "hi", "alices-chat")
    made_up = ask(bob, "hi", "does-not-exist")
    assert someone_elses.status_code == made_up.status_code == 404
    assert someone_elses.json() == made_up.json()


def test_user_id_comes_from_the_token_not_the_body(db, answers, published):
    r = bob.post("/chat", json={"question": "hi", "user_id": "alice"})
    assert db.conversations[r.json()["conversation_id"]]["user_id"] == "bob"


# fallback and failures


def test_fallback_answer_is_saved_with_no_citations(db, monkeypatch, published):
    monkeypatch.setattr(main, "search", lambda q, cid: [])
    ask(alice, "where is the library?")
    assert db.messages[1] == {
        "conversation_id": db.messages[0]["conversation_id"],
        "role": "assistant",
        "content": FALLBACK_ANSWER,
        "citations": [],
    }


def test_llm_failure_saves_nothing(db, monkeypatch, published):
    monkeypatch.setattr(main, "search", lambda q, cid: FAKE_SNIPPETS)

    def broken(messages):
        raise RuntimeError("OpenRouter error 500")

    monkeypatch.setattr(main, "ask", broken)
    assert ask(alice, "anything").status_code == 502
    assert db.conversations == {}
    assert db.messages == []


def test_retrieval_failure_saves_nothing(db, monkeypatch, published):
    def down(q, cid):
        raise httpx.ConnectError("refused")

    monkeypatch.setattr(main, "search", down)
    assert ask(alice, "anything").status_code == 503
    assert db.conversations == {}
    assert db.messages == []


# AnswerGenerated


def test_event_carries_user_and_conversation_and_is_sent_after_saving(answers, published):
    conversation_id = ask(alice, "What if I miss an exam?").json()["conversation_id"]
    assert published == [{"user_id": "alice", "conversation_id": conversation_id, "commits": 1}]


def test_event_payload_has_user_id_and_conversation_id(monkeypatch):
    connection = MagicMock()
    monkeypatch.setattr(main.pika, "BlockingConnection", lambda params: connection)
    monkeypatch.setenv("RABBITMQ_URL", "amqp://guest:guest@localhost:5672/")

    result = {"answer": "Zero marks [1].", "citations": [CITATION]}
    main.publish_answer_generated("q", result, "corr-1", "alice", "conv-1", True)

    body = connection.channel.return_value.basic_publish.call_args.kwargs["body"]
    event = json.loads(body)
    assert event["eventType"] == "AnswerGenerated"
    assert event["correlationId"] == "corr-1"
    assert event["payload"] == {
        "question": "q",
        "answer": "Zero marks [1].",
        "citations": [CITATION],
        "user_id": "alice",
        "conversation_id": "conv-1",
        "cached": True,
    }


def test_answer_generated_publish_uses_short_broker_timeouts(monkeypatch):
    seen = []

    def connect(params):
        seen.append(params)
        return MagicMock()

    monkeypatch.setattr(main.pika, "BlockingConnection", connect)
    monkeypatch.setenv("RABBITMQ_URL", "amqp://guest:guest@localhost:5672/")

    main.publish_answer_generated("q", {"answer": "a", "citations": []}, "corr-1", "alice", "conv-1", False)

    params = seen[0]
    assert params.socket_timeout == main.SOCKET_TIMEOUT
    assert params.stack_timeout == main.STACK_TIMEOUT
    assert params.blocked_connection_timeout == main.BLOCKED_CONNECTION_TIMEOUT
