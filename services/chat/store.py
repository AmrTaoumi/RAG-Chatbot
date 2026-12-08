import uuid
from datetime import timezone

from psycopg.types.json import Jsonb  # psycopg's wrapper for saving a Python list or dict into a jsonb column.

TITLE_MAX = 100


TABLES = [
    """
    CREATE TABLE IF NOT EXISTS conversations (
        id         TEXT PRIMARY KEY,
        user_id    TEXT NOT NULL,
        title      TEXT NOT NULL,
        created_at TIMESTAMPTZ NOT NULL DEFAULT now()
    )
    """,
    "CREATE INDEX IF NOT EXISTS conversations_user_id_idx ON conversations (user_id, created_at)",
    """
    CREATE TABLE IF NOT EXISTS messages (
        id              TEXT PRIMARY KEY,
        conversation_id TEXT NOT NULL REFERENCES conversations(id) ON DELETE CASCADE,
        role            TEXT NOT NULL CHECK (role IN ('user', 'assistant')),
        content         TEXT NOT NULL,
        citations       JSONB NOT NULL DEFAULT '[]',
        created_at      TIMESTAMPTZ NOT NULL DEFAULT now()
    )
    """,
    "CREATE INDEX IF NOT EXISTS messages_conversation_id_idx ON messages (conversation_id, created_at)",
]


def ensure_tables(conn):
    for sql in TABLES:
        conn.execute(sql)


def create_conversation(conn, user_id, title):  # start a new chat
    conversation_id = str(uuid.uuid4())
    conn.execute(
        "INSERT INTO conversations (id, user_id, title) VALUES (%s, %s, %s)",
        (conversation_id, user_id, title[:TITLE_MAX]),
    )
    return conversation_id


def conversation_belongs_to(conn, conversation_id, user_id):
    row = conn.execute(
        "SELECT 1 FROM conversations WHERE id = %s AND user_id = %s",
        (conversation_id, user_id),
    ).fetchone()
    return row is not None


def add_message(conn, conversation_id, role, content, citations=None):  # adds row for user and one for assistent
    conn.execute(
        "INSERT INTO messages (id, conversation_id, role, content, citations) VALUES (%s, %s, %s, %s, %s)",
        (str(uuid.uuid4()), conversation_id, role, content, Jsonb(citations or [])),
    )


def utc_timestamp(value):
    return value.astimezone(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")


def with_utc_timestamps(rows):
    return [{**row, "created_at": utc_timestamp(row["created_at"])} for row in rows]


def list_conversations(conn, user_id):  # gives all conversations owned by this user
    return with_utc_timestamps(
        conn.execute(
            "SELECT id, title, created_at FROM conversations WHERE user_id = %s ORDER BY created_at DESC",
            (user_id,),
        ).fetchall()
    )


def list_messages(conn, conversation_id):  # gives all messages in a specific conversation from oldest first
    return with_utc_timestamps(
        conn.execute(
            "SELECT role, content, citations, created_at FROM messages "
            "WHERE conversation_id = %s ORDER BY created_at, role = 'assistant'",
            (conversation_id,),
        ).fetchall()
    )


def delete_conversation(conn, conversation_id, user_id):  # delete this conversation, but only if it's this user's
    row = conn.execute(
        "DELETE FROM conversations WHERE id = %s AND user_id = %s RETURNING id",
        (conversation_id, user_id),
    ).fetchone()
    return row is not None
