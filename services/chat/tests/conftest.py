import threading
from types import SimpleNamespace

import pytest

import limits
import main
from tests.fake_limits import NOW, FakeLimitsDb
from tests.fake_store import STORE_FUNCTIONS, FakeStore


@pytest.fixture(autouse=True)
def cleanup_starts(monkeypatch):
    # the real cleanup thread needs Postgres
    starts = []

    def start():
        starts.append(threading.Event())
        return starts[-1]

    monkeypatch.setattr(main, "cleanup", SimpleNamespace(start=start, INTERVAL=3600))
    return starts


@pytest.fixture(autouse=True)
def consumer_starts(monkeypatch):
    # the real consumer needs RabbitMQ
    starts = []
    monkeypatch.setattr(main, "consumer", SimpleNamespace(start=lambda: starts.append("consumer"), connected=False))
    return starts


@pytest.fixture
def limits_db(monkeypatch):
    fake = FakeLimitsDb()
    monkeypatch.setattr(limits, "connect", lambda: fake)
    # only the clock limits.py sees, so the login tokens stay valid
    monkeypatch.setattr(limits, "time", SimpleNamespace(time=lambda: NOW))
    return fake


@pytest.fixture
def db(monkeypatch, limits_db):  # /chat counts every request, so it needs both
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


@pytest.fixture(autouse=True)
def fresh_publisher():
    # drop any connection left by the previous test
    main.publisher.close()
    yield
    main.publisher.close()
