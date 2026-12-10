import pytest

import main
from tests.fake_store import STORE_FUNCTIONS, FakeStore


@pytest.fixture
def db(monkeypatch):
    fake = FakeStore()
    for name in STORE_FUNCTIONS:
        monkeypatch.setattr(main.store, name, getattr(fake, name))
    main.app.dependency_overrides[main.get_conn] = lambda: fake
    yield fake
    main.app.dependency_overrides.clear()
