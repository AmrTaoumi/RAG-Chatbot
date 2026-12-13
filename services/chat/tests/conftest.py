from types import SimpleNamespace

import pytest

import limits
import main
from tests.fake_limits import NOW, FakeLimitsDb
from tests.fake_store import STORE_FUNCTIONS, FakeStore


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
