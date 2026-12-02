import uuid


class FakeStore:
    """Stands in for the database, so the tests run in CI without Postgres."""

    def __init__(self):
        self.conversations = {}
        self.messages = []
        self.commits = 0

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


STORE_FUNCTIONS = ("create_conversation", "conversation_belongs_to", "add_message")