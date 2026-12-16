import uuid
from datetime import timezone

from psycopg.types.json import Jsonb  # psycopg's wrapper for saving a Python list or dict into a jsonb column.

TITLE_MAX = 100


TABLES = [
    # db/init/001_chunks.sql enables pgvector too, but chat should not depend on it for semantic_cache
    "CREATE EXTENSION IF NOT EXISTS vector",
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
    # Tier 2 semantic cache: one row per answered question, shared by all users and holding no user data.
    # No vector index: the cache stays small, and an HNSW index filtered on expires_at could miss rows.
    """
    CREATE TABLE IF NOT EXISTS semantic_cache (
        id         TEXT PRIMARY KEY,
        question   TEXT NOT NULL,
        embedding  vector(384) NOT NULL,
        answer     TEXT NOT NULL,
        citations  JSONB NOT NULL DEFAULT '[]',
        created_at TIMESTAMPTZ NOT NULL DEFAULT now(),
        expires_at TIMESTAMPTZ NOT NULL
    )
    """,
    # Tier 2 rate limits: one counter per key and fixed window. The primary key makes each count
    # one atomic INSERT ... ON CONFLICT (key, window_start) DO UPDATE.
    """
    CREATE TABLE IF NOT EXISTS rate_limits (
        key          TEXT NOT NULL,
        window_start TIMESTAMPTZ NOT NULL,
        count        INTEGER NOT NULL DEFAULT 0,
        PRIMARY KEY (key, window_start)
    )
    """,
]


def ensure_tables(conn):
    for sql in TABLES:
        conn.execute(sql)


def clear_cache(conn):
    return conn.execute("DELETE FROM semantic_cache").rowcount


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


# one row per message: chat adds the question, then the answer
def add_message(conn, conversation_id, role, content, citations=None):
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


def to_vector(embedding):  # pgvector accepts a vector written as text, like retrieval sends it
    return "[" + ",".join(str(x) for x in embedding) + "]"


def find_cached_answer(conn, embedding, min_similarity):  # the closest unexpired answer, if it is similar enough
    row = conn.execute(
        "SELECT question, answer, citations, 1 - (embedding <=> %(v)s::vector) AS similarity FROM semantic_cache "
        "WHERE expires_at > now() ORDER BY embedding <=> %(v)s::vector LIMIT 1",
        {"v": to_vector(embedding)},
    ).fetchone()
    if row is None or row["similarity"] < min_similarity:
        return None
    return {"question": row["question"], "answer": row["answer"], "citations": row["citations"]}


def save_cached_answer(conn, question, embedding, result, ttl_hours):  # shared by all users, so no user data
    conn.execute(
        "INSERT INTO semantic_cache (id, question, embedding, answer, citations, expires_at) "
        "VALUES (%s, %s, %s::vector, %s, %s, now() + %s * interval '1 hour')",
        (str(uuid.uuid4()), question, to_vector(embedding), result["answer"], Jsonb(result["citations"]), ttl_hours),
    )


def delete_expired_cache(conn):
    return conn.execute("DELETE FROM semantic_cache WHERE expires_at < now()").rowcount
