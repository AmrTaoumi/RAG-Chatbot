import ast
from pathlib import Path
from unittest.mock import MagicMock

from fastapi.testclient import TestClient

import embedder
import main
from tests.tokens import TEST_KEY

RETRIEVAL_MAIN = Path(__file__).resolve().parents[2] / "retrieval" / "main.py"


def retrieval_constants():
    # read retrieval's settings from its source: importing it would load the real model
    tree = ast.parse(RETRIEVAL_MAIN.read_text())
    return {
        target.id: node.value.value
        for node in tree.body
        if isinstance(node, ast.Assign) and isinstance(node.value, ast.Constant)
        for target in node.targets
        if isinstance(target, ast.Name)
    }


def test_chat_uses_retrievals_model_and_query_prefix():
    # same model, prefix and normalisation, so a question gets the same vector in both services
    constants = retrieval_constants()
    assert constants["MODEL_NAME"] == embedder.MODEL_NAME == "BAAI/bge-small-en-v1.5"
    assert constants["QUERY_PREFIX"] == embedder.QUERY_PREFIX


def test_load_model_loads_bge_small(monkeypatch):
    loaded = []
    monkeypatch.setattr(embedder, "SentenceTransformer", lambda name: loaded.append(name) or "model")
    assert embedder.load_model() == "model"
    assert loaded == ["BAAI/bge-small-en-v1.5"]


def test_embed_question_adds_the_query_prefix_and_normalises():
    model = MagicMock()
    model.encode.return_value.tolist.return_value = [0.1] * 384
    vector = embedder.embed_question(model, "what is the late penalty?")
    assert vector == [0.1] * 384
    model.encode.assert_called_once_with(
        "Represent this sentence for searching relevant passages: what is the late penalty?",
        normalize_embeddings=True,
    )


def test_model_loads_once_at_startup_not_per_request(monkeypatch):
    monkeypatch.setenv("DATABASE_URL", "postgresql://test")
    monkeypatch.setattr(main.psycopg, "connect", MagicMock())
    monkeypatch.setattr(main.store, "ensure_tables", lambda conn: None)
    # the real test key, so tests that run after this one still accept their tokens
    monkeypatch.setattr(main, "load_public_key", lambda path: TEST_KEY.public_key())
    models = []

    def load_model():
        models.append(object())
        return models[-1]

    monkeypatch.setattr(main.embedder, "load_model", load_model)

    with TestClient(main.app) as client:
        assert client.get("/health").status_code == 200
        assert client.get("/health").status_code == 200

    assert len(models) == 1
    assert main.app.state.embedding_model is models[0]
