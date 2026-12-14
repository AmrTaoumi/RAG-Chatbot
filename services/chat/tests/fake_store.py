import uuid


class FakeStore:
    """Stands in for the database, so the tests run in CI without Postgres."""

    def __init__(self):
        self.conversations = {}
        self.messages = []
        self.commits = 0
        self.cache = []

    # the fake also stands in for the connection
    def commit(self):
        self.commits += 1

    def create_conversation(self, conn, user_id, title):
        conversation_id = str(uuid.uuid4())
        self.conversations[conversation_id] = {"user_id": user_id, "title": title}
        return conversation_id

    def conversation_belongs_to(self, conn, conversation_id, user_id):
        conversation = self.conversations.get(conversation_id)
        return conversation is not None and conversation["user_id"] == user_id

    def add_message(self, conn, conversation_id, role, content, citations=None):
        self.messages.append(
            {"conversation_id": conversation_id, "role": role, "content": content, "citations": citations or []}
        )

    # dicts and lists keep insertion order, so the last one added is the newest
    def list_conversations(self, conn, user_id):
        mine = [{"id": cid, "title": c["title"]} for cid, c in self.conversations.items() if c["user_id"] == user_id]
        return list(reversed(mine))

    def list_messages(self, conn, conversation_id):
        return [
            {"role": m["role"], "content": m["content"], "citations": m["citations"]}
            for m in self.messages
            if m["conversation_id"] == conversation_id
        ]

    def delete_conversation(self, conn, conversation_id, user_id):
        if not self.conversation_belongs_to(conn, conversation_id, user_id):
            return False
        del self.conversations[conversation_id]
        # like ON DELETE CASCADE, the messages go too
        self.messages = [m for m in self.messages if m["conversation_id"] != conversation_id]
        return True

    def find_cached_answer(self, conn, embedding, min_similarity):
        # the vectors are normalised, so the dot product is the cosine similarity
        for entry in self.cache:
            if sum(a * b for a, b in zip(entry["embedding"], embedding)) >= min_similarity:
                return {"question": entry["question"], "answer": entry["answer"], "citations": entry["citations"]}
        return None

    def save_cached_answer(self, conn, question, embedding, result, ttl_hours):
        self.cache.append({"question": question, "embedding": embedding, **result})


STORE_FUNCTIONS = (
    "create_conversation",
    "conversation_belongs_to",
    "add_message",
    "list_conversations",
    "list_messages",
    "delete_conversation",
    "find_cached_answer",
    "save_cached_answer",
)
