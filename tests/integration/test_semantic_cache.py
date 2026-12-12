"""Semantic cache (Tier 2): a repeated question is answered from the cache, without retrieval or the LLM."""

import httpx
import pytest

from helpers import CHAT_URL, FALLBACK_ANSWER, check_event, check_response

PAGES = [
    {
        "page": 2,
        "text": "Members of the campus rowing club must pass a swimming test before their first outing "
        "on the river. The test is held every Monday at the sports centre pool.",
    },
]
QUESTION = "What must rowing club members do before their first outing on the river?"


def ask(user, question):
    headers = {"Authorization": f"Bearer {user['access_token']}"}
    return httpx.post(f"{CHAT_URL}/chat", json={"question": question}, headers=headers, timeout=60)


def test_same_question_is_answered_from_the_cache(empty_cache, index_pages, user, other_user, listen):
    index_pages("Rowing Club Rules (integration test)", PAGES)
    listener = listen("retrieval.completed", "answer.generated")

    first = ask(user, QUESTION)
    assert first.status_code == 200, first.text
    check_response("chat", first.json())
    assert first.json()["answer"] != FALLBACK_ANSWER
    assert first.json()["cached"] is False

    # another user asking the same question gets the cached answer
    second = ask(other_user, QUESTION)
    assert second.status_code == 200, second.text
    body = second.json()
    check_response("chat", body)
    assert body["cached"] is True
    assert (body["answer"], body["citations"]) == (first.json()["answer"], first.json()["citations"])
    assert second.elapsed.total_seconds() < 0.5

    answered = listener.wait_for(
        "AnswerGenerated", lambda e: e["payload"]["conversation_id"] == body["conversation_id"]
    )
    check_event(answered)
    assert answered["payload"]["cached"] is True
    assert answered["payload"]["user_id"] == other_user["user_id"]
    # a hit skips retrieval, so no RetrievalCompleted has this request's correlation ID
    with pytest.raises(AssertionError):
        listener.wait_for("RetrievalCompleted", lambda e: e["correlationId"] == answered["correlationId"], timeout=3)

    # the hit is saved in the asking user's own conversation
    headers = {"Authorization": f"Bearer {other_user['access_token']}"}
    response = httpx.get(f"{CHAT_URL}/conversations/{body['conversation_id']}/messages", headers=headers, timeout=10)
    assert response.status_code == 200, response.text
    assert [m["content"] for m in response.json()["messages"]] == [QUESTION, body["answer"]]


def test_expired_answer_is_a_miss(empty_cache, db, index_pages, user):
    index_pages("Rowing Club Rules (integration test)", PAGES)
    assert ask(user, QUESTION).json()["cached"] is False

    db.execute("UPDATE semantic_cache SET expires_at = now() - interval '1 minute'")
    response = ask(user, QUESTION)
    assert response.status_code == 200, response.text
    assert response.json()["cached"] is False
