"""Tier 2 groundwork in chat: its two tables exist, and it embeds a question like retrieval does."""

import json
import uuid
from datetime import datetime, timezone

import pytest

from helpers import compose

QUESTION = "What happens if I submit my coursework late?"

UPSERT = """
    INSERT INTO rate_limits (key, window_start, count) VALUES (%s, %s, 1)
    ON CONFLICT (key, window_start) DO UPDATE SET count = rate_limits.count + 1
    RETURNING count
"""


def test_chat_created_the_tier2_tables(db):
    tables = db.execute(
        "SELECT to_regclass('semantic_cache') IS NOT NULL, to_regclass('rate_limits') IS NOT NULL"
    ).fetchone()
    assert tables == (True, True)
    embedding_type = db.execute(
        "SELECT format_type(atttypid, atttypmod) FROM pg_attribute "
        "WHERE attrelid = 'semantic_cache'::regclass AND attname = 'embedding'"
    ).fetchone()
    assert embedding_type == ("vector(384)",)


def test_rate_limit_count_is_one_upsert_per_key_and_window(db):
    key = f"user:integration-{uuid.uuid4()}"
    window = datetime.now(timezone.utc).replace(second=0, microsecond=0)
    try:
        assert db.execute(UPSERT, (key, window)).fetchone() == (1,)
        assert db.execute(UPSERT, (key, window)).fetchone() == (2,)
    finally:
        db.execute("DELETE FROM rate_limits WHERE key = %s", (key,))


def embedding_in(service, code):
    # the services log to stdout as well, so the vector is the last line
    output = compose("exec", "-T", service, "python", "-c", f"import json, sys; {code}", QUESTION)
    return json.loads(output.strip().splitlines()[-1])


def test_chat_embeds_a_question_like_retrieval():
    chat = embedding_in(
        "chat", "import embedder; print(json.dumps(embedder.embed_question(embedder.load_model(), sys.argv[1])))"
    )
    retrieval = embedding_in("retrieval", "import main; print(json.dumps(main.embed(sys.argv[1])))")
    assert len(chat) == 384
    assert chat == pytest.approx(retrieval, abs=1e-6)
