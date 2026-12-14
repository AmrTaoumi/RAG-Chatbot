from types import SimpleNamespace

import pytest

import main
from tests.fake_store import STORE_FUNCTIONS, FakeStore


@pytest.fixture(autouse=True)
def consumer_starts(monkeypatch):
    # the real consumer needs RabbitMQ
    starts = []
    monkeypatch.setattr(main, "consumer", SimpleNamespace(start=lambda: starts.append("consumer"), connected=False))
    return starts


@pytest.fixture
def db(monkeypatch):
    fake = FakeStore()
    for name in STORE_FUNCTIONS:
        monkeypatch.setattr(main.store, name, getattr(fake, name))
    main.app.dependency_overrides[main.get_conn] = lambda: fake
    yield fake
    main.app.dependency_overrides.clear()


@pytest.fixture(autouse=True)
def fake_embed(monkeypatch):
    """Each different question gets its own one-hot vector, so only the same question is similar."""
    seen = {}

    def embed(question):
        vector = [0.0] * 384
        vector[seen.setdefault(question, len(seen)) % 384] = 1.0
        return vector

    monkeypatch.setattr(main, "embed", embed)
