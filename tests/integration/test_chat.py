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


def test_chat_answers_with_a_citation_and_publishes_events(empty_cache, index_pages, user, listen):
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
    assert retrieved["payload"]["k"] == 6  # TOP_K in docker-compose.test.yml
    assert retrieved["payload"]["results"][0]["doc_id"] == doc["doc_id"]
    assert answered["payload"]["question"] == QUESTION
    assert answered["payload"]["answer"] == body["answer"]
    assert answered["payload"]["citations"] == body["citations"]
    assert answered["payload"]["user_id"] == user["user_id"]


def test_conversation_is_saved_listed_and_deleted(user):
    headers = {"Authorization": f"Bearer {user['access_token']}"}
    # any answer works here, the stub LLM's or the fallback; the test only checks it was saved
    response = httpx.post(f"{CHAT_URL}/chat", json={"question": QUESTION}, headers=headers, timeout=60)
    assert response.status_code == 200, response.text
    body = response.json()
    conversation_id = body["conversation_id"]

    response = httpx.get(f"{CHAT_URL}/conversations", headers=headers, timeout=10)
    assert response.status_code == 200, response.text
    check_response("conversations", response.json())
    # a new user, so this is their only conversation
    [conversation] = response.json()["conversations"]
    assert (conversation["id"], conversation["title"]) == (conversation_id, QUESTION[:100])

    messages_url = f"{CHAT_URL}/conversations/{conversation_id}/messages"
    response = httpx.get(messages_url, headers=headers, timeout=10)
    assert response.status_code == 200, response.text
    check_response("messages", response.json())
    question, answer = response.json()["messages"]
    assert (question["role"], question["content"], question["citations"]) == ("user", QUESTION, [])
    assert (answer["role"], answer["content"], answer["citations"]) == ("assistant", body["answer"], body["citations"])

    response = httpx.delete(f"{CHAT_URL}/conversations/{conversation_id}", headers=headers, timeout=10)
    assert response.status_code == 204, response.text
    response = httpx.get(messages_url, headers=headers, timeout=10)
    assert response.status_code == 404
    assert response.json() == {"detail": "conversation not found"}


def test_users_cannot_see_or_change_each_others_conversations(user, other_user):
    owner = {"Authorization": f"Bearer {user['access_token']}"}
    other = {"Authorization": f"Bearer {other_user['access_token']}"}
    response = httpx.post(f"{CHAT_URL}/chat", json={"question": QUESTION}, headers=owner, timeout=60)
    assert response.status_code == 200, response.text
    conversation_id = response.json()["conversation_id"]
    conversation_url = f"{CHAT_URL}/conversations/{conversation_id}"

    # another user gets the same 404 as for a conversation that doesn't exist, so it can't tell the ID is real
    continue_body = {"question": QUESTION, "conversation_id": conversation_id}
    for response in (
        httpx.get(f"{conversation_url}/messages", headers=other, timeout=10),
        httpx.delete(conversation_url, headers=other, timeout=10),
        httpx.post(f"{CHAT_URL}/chat", json=continue_body, headers=other, timeout=60),
    ):
        assert response.status_code == 404, response.text
        assert response.json() == {"detail": "conversation not found"}

    # a new user, so their list is empty
    response = httpx.get(f"{CHAT_URL}/conversations", headers=other, timeout=10)
    assert response.status_code == 200, response.text
    assert response.json()["conversations"] == []

    # the other user's delete changed nothing: the owner still has both messages
    response = httpx.get(f"{conversation_url}/messages", headers=owner, timeout=10)
    assert response.status_code == 200, response.text
    assert len(response.json()["messages"]) == 2

    response = httpx.delete(conversation_url, headers=owner, timeout=10)
    assert response.status_code == 204, response.text
