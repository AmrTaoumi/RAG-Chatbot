from fastapi.testclient import TestClient

import main
from tests.tokens import TEST_KEY, bearer, make_token

main.app.state.public_key = TEST_KEY.public_key()

layla = TestClient(main.app, headers=bearer(make_token(sub="alice")))
mario = TestClient(main.app, headers=bearer(make_token(sub="bob")))
anonymous = TestClient(main.app)

CITATION = {"title": "Regs", "url": "https://example.ac.uk/r.pdf", "page": 3}


def chat_with(db, user_id, title, answer="an answer"):
    """Save one question and answer straight into the fake database."""
    conversation_id = db.create_conversation(None, user_id, title)
    db.add_message(None, conversation_id, "user", title)
    db.add_message(None, conversation_id, "assistant", answer, [CITATION])
    return conversation_id


# GET /conversations


def test_list_returns_only_my_conversations_newest_first(db):
    first = chat_with(db, "alice", "first question")
    chat_with(db, "bob", "bob's question")
    second = chat_with(db, "alice", "second question")
    r = layla.get("/conversations")
    assert r.status_code == 200
    assert [c["id"] for c in r.json()["conversations"]] == [second, first]
    assert [c["title"] for c in r.json()["conversations"]] == ["second question", "first question"]


def test_list_is_empty_for_a_new_user(db):
    chat_with(db, "alice", "mine")
    assert mario.get("/conversations").json() == {"conversations": []}


# GET /conversations/{id}/messages


def test_messages_come_back_in_order(db):
    conversation_id = chat_with(db, "alice", "What if I miss an exam?", "Zero marks [1].")
    db.add_message(None, conversation_id, "user", "And a resit?")
    db.add_message(None, conversation_id, "assistant", "You can resit once.", [])
    r = layla.get(f"/conversations/{conversation_id}/messages")
    assert r.status_code == 200
    body = r.json()
    assert body["conversation_id"] == conversation_id
    assert [(m["role"], m["content"]) for m in body["messages"]] == [
        ("user", "What if I miss an exam?"),
        ("assistant", "Zero marks [1]."),
        ("user", "And a resit?"),
        ("assistant", "You can resit once."),
    ]
    assert body["messages"][1]["citations"] == [CITATION]


def test_messages_of_another_users_conversation_is_404(db):
    conversation_id = chat_with(db, "alice", "mine")
    r = mario.get(f"/conversations/{conversation_id}/messages")
    assert r.status_code == 404
    assert r.json() == {"detail": "conversation not found"}


def test_messages_of_unknown_conversation_is_the_same_404(db):
    chat_with(db, "alice", "mine")
    someone_elses = mario.get(f"/conversations/{next(iter(db.conversations))}/messages")
    made_up = mario.get("/conversations/does-not-exist/messages")
    assert someone_elses.status_code == made_up.status_code == 404
    assert someone_elses.json() == made_up.json()


# DELETE /conversations/{id}


def test_delete_removes_the_conversation_and_its_messages(db):
    conversation_id = chat_with(db, "alice", "mine")
    other = chat_with(db, "alice", "keep me")
    commits_before = db.commits
    r = layla.delete(f"/conversations/{conversation_id}")
    assert r.status_code == 204
    assert db.commits == commits_before + 1
    assert r.content == b""
    assert list(db.conversations) == [other]
    assert all(m["conversation_id"] == other for m in db.messages)
    assert layla.get(f"/conversations/{conversation_id}/messages").status_code == 404


def test_delete_another_users_conversation_is_404_and_keeps_it(db):
    conversation_id = chat_with(db, "alice", "mine")
    r = mario.delete(f"/conversations/{conversation_id}")
    assert r.status_code == 404
    assert conversation_id in db.conversations
    assert len(db.messages) == 2


def test_delete_unknown_conversation_is_404(db):
    assert layla.delete("/conversations/does-not-exist").status_code == 404


def test_delete_twice_is_404_the_second_time(db):
    conversation_id = chat_with(db, "alice", "mine")
    assert layla.delete(f"/conversations/{conversation_id}").status_code == 204
    assert layla.delete(f"/conversations/{conversation_id}").status_code == 404


# login needed


def test_every_history_endpoint_needs_a_token(db):
    conversation_id = chat_with(db, "alice", "mine")
    assert anonymous.get("/conversations").status_code == 401
    assert anonymous.get(f"/conversations/{conversation_id}/messages").status_code == 401
    assert anonymous.delete(f"/conversations/{conversation_id}").status_code == 401
    assert conversation_id in db.conversations
