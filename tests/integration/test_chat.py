"""Chat: a logged-in user gets an answer with a citation, and the chat flow's events go out.

Chat talks to the stub LLM from docker-compose.test.yml, which always cites source [1],
so the citation is the top search result.
"""

import httpx

from helpers import CHAT_URL, FALLBACK_ANSWER, check_event, check_response

PAGES = [
    {
        "page": 4,
        "text": "A member of the campus chess club may borrow a tournament clock from the porters' lodge "
        "for up to three days. A clock returned late costs the member two pounds per day.",
    },
]
QUESTION = "How long can a chess club member borrow a tournament clock for?"


def test_chat_answers_with_a_citation_and_publishes_events(index_pages, user, listen):
    doc = index_pages("Chess Club Rules (integration test)", PAGES)
    listener = listen("retrieval.completed", "answer.generated")

    response = httpx.post(
        f"{CHAT_URL}/chat",
        json={"question": QUESTION},
        headers={"Authorization": f"Bearer {user['access_token']}"},
        timeout=60,
    )

    assert response.status_code == 200, response.text
    body = response.json()
    check_response("chat", body)
    assert body["answer"] != FALLBACK_ANSWER
    assert body["citations"][0] == {"title": doc["title"], "url": doc["url"], "page": 4}

    # chat makes one correlation ID per request and doesn't return it, so find AnswerGenerated
    # by the conversation, then the RetrievalCompleted with the same correlation ID
    answered = listener.wait_for(
        "AnswerGenerated", lambda e: e["payload"]["conversation_id"] == body["conversation_id"]
    )
    retrieved = listener.wait_for("RetrievalCompleted", lambda e: e["correlationId"] == answered["correlationId"])
    for event in (answered, retrieved):
        check_event(event)

    assert retrieved["payload"]["query"] == QUESTION
    assert retrieved["payload"]["k"] == 8
    assert retrieved["payload"]["results"][0]["doc_id"] == doc["doc_id"]
    assert answered["payload"]["question"] == QUESTION
    assert answered["payload"]["answer"] == body["answer"]
    assert answered["payload"]["citations"] == body["citations"]
    assert answered["payload"]["user_id"] == user["user_id"]
