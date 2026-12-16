import uuid
from datetime import datetime, timedelta, timezone

import psycopg
import pytest
from cryptography.hazmat.primitives.asymmetric import rsa
from fastapi.testclient import TestClient

import main
import security

EMAIL = "student@lancaster.ac.uk"
PASSWORD = "correct horse"


class FakeStore:
    # Stands in for the database, so these tests run in CI without Postgres

    def __init__(self):
        self.users = {}
        self.refresh_tokens = []
        self.commits = 0

    # the fake also stands in for the connection
    def commit(self):
        self.commits += 1

    def create_user(self, conn, email, password_hash):
        if any(u["email"] == email for u in self.users.values()):
            return None
        user_id = str(uuid.uuid4())
        self.users[user_id] = {"id": user_id, "email": email, "password_hash": password_hash}
        return user_id

    def get_user_by_email(self, conn, email):
        return next((u for u in self.users.values() if u["email"] == email), None)

    def get_user_by_id(self, conn, user_id):
        user = self.users.get(user_id)
        return {"id": user["id"], "email": user["email"]} if user else None

    def save_refresh_token(self, conn, user_id, token_hash, expires_at):
        self.refresh_tokens.append(
            {"user_id": user_id, "token_hash": token_hash, "expires_at": expires_at, "revoked_at": None}
        )

    def get_refresh_token(self, conn, token_hash):
        return next((t for t in self.refresh_tokens if t["token_hash"] == token_hash), None)

    def rotate_refresh_token(self, conn, old_hash, new_hash, expires_at):
        token = self.get_refresh_token(conn, old_hash)
        now = datetime.now(timezone.utc)
        if token is None or token["revoked_at"] is not None or token["expires_at"] <= now:
            return None
        token["revoked_at"] = now
        self.save_refresh_token(conn, token["user_id"], new_hash, expires_at)
        return token["user_id"]

    def revoke_refresh_token(self, conn, token_hash):
        token = self.get_refresh_token(conn, token_hash)
        if token is None or token["revoked_at"] is not None:
            return None
        token["revoked_at"] = datetime.now(timezone.utc)
        return token["user_id"]

    def revoke_all_refresh_tokens(self, conn, user_id):
        for token in self.refresh_tokens:
            if token["user_id"] == user_id and token["revoked_at"] is None:
                token["revoked_at"] = datetime.now(timezone.utc)


STORE_FUNCTIONS = (
    "create_user",
    "get_user_by_email",
    "get_user_by_id",
    "save_refresh_token",
    "get_refresh_token",
    "rotate_refresh_token",
    "revoke_refresh_token",
    "revoke_all_refresh_tokens",
)


@pytest.fixture(scope="module")
def key():
    return rsa.generate_private_key(public_exponent=65537, key_size=2048)


@pytest.fixture
def db(monkeypatch, key):
    fake = FakeStore()
    for name in STORE_FUNCTIONS:
        monkeypatch.setattr(main.store, name, getattr(fake, name))
    monkeypatch.setattr(main.app.state, "private_key", key, raising=False)
    main.app.dependency_overrides[main.get_conn] = lambda: fake
    yield fake
    main.app.dependency_overrides.clear()


@pytest.fixture
def published(monkeypatch, db):
    # records publishes instead of sending them, with the commit count at that point
    calls = []

    def publish(event_type, user_id):
        calls.append({"event_type": event_type, "user_id": user_id, "commits_before": db.commits})

    monkeypatch.setattr(main.events, "publish_user_event", publish)
    return calls


@pytest.fixture
def client(db, published):
    return TestClient(main.app)


def register(client, email=EMAIL, password=PASSWORD):
    return client.post("/auth/register", json={"email": email, "password": password})


def login(client, email=EMAIL, password=PASSWORD):
    return client.post("/auth/login", json={"email": email, "password": password})


# register


def test_register_returns_201_with_user_id_and_email(client, db):
    r = register(client)
    assert r.status_code == 201
    body = r.json()
    assert body["email"] == EMAIL
    assert body["user_id"] in db.users


def test_register_lowercases_email(client):
    r = register(client, email="Student@Lancaster.AC.UK")
    assert r.json()["email"] == EMAIL


@pytest.mark.parametrize("second", [EMAIL, "STUDENT@lancaster.ac.uk"])
def test_register_duplicate_email_returns_409(client, second):
    register(client)
    r = register(client, email=second)
    assert r.status_code == 409


def test_register_short_password_returns_422(client):
    assert register(client, password="short").status_code == 422


def test_register_invalid_email_returns_422(client):
    assert register(client, email="not-an-email").status_code == 422


def test_register_stores_only_a_password_hash(client, db):
    register(client)
    (user,) = db.users.values()
    assert user["password_hash"] != PASSWORD
    assert PASSWORD not in user["password_hash"]
    assert security.verify_password(user["password_hash"], PASSWORD)


# login


def test_login_returns_access_token(client, key):
    register(client)
    r = login(client)
    assert r.status_code == 200
    body = r.json()
    assert body["token_type"] == "bearer"
    assert body["expires_in"] == 900
    claims = security.decode_access_token(key.public_key(), body["access_token"])
    assert claims["email"] == EMAIL


def test_login_sets_refresh_cookie_with_safe_flags(client):
    register(client)
    r = login(client)
    cookie = r.headers["set-cookie"].lower()
    assert cookie.startswith("refresh_token=")
    assert "httponly" in cookie
    assert "samesite=strict" in cookie
    assert "path=/auth" in cookie
    assert "max-age=604800" in cookie


def test_login_stores_only_the_refresh_token_hash(client, db):
    register(client)
    r = login(client)
    token = r.cookies["refresh_token"]
    (saved,) = db.refresh_tokens
    assert saved["token_hash"] == security.hash_refresh_token(token)
    assert saved["token_hash"] != token


def test_login_is_case_insensitive_on_email(client):
    register(client)
    assert login(client, email="STUDENT@Lancaster.ac.uk").status_code == 200


def test_wrong_password_and_unknown_email_get_the_same_401(client):
    register(client)
    wrong_password = login(client, password="wrong horse")
    unknown_email = login(client, email="nobody@lancaster.ac.uk")
    assert wrong_password.status_code == unknown_email.status_code == 401
    assert wrong_password.json() == unknown_email.json()


def test_failed_login_sets_no_cookie(client, db):
    register(client)
    r = login(client, password="wrong horse")
    assert "set-cookie" not in r.headers
    assert db.refresh_tokens == []


# /auth/me


def test_me_with_valid_token_returns_user(client):
    user_id = register(client).json()["user_id"]
    token = login(client).json()["access_token"]
    r = client.get("/auth/me", headers={"Authorization": f"Bearer {token}"})
    assert r.status_code == 200
    assert r.json() == {"user_id": user_id, "email": EMAIL}


def test_me_without_token_returns_401(client):
    r = client.get("/auth/me")
    assert r.status_code == 401
    assert r.headers["www-authenticate"] == "Bearer"


def test_me_with_garbage_token_returns_401(client):
    r = client.get("/auth/me", headers={"Authorization": "Bearer not-a-token"})
    assert r.status_code == 401


def test_me_for_deleted_user_returns_401(client, db):
    register(client)
    token = login(client).json()["access_token"]
    db.users.clear()
    r = client.get("/auth/me", headers={"Authorization": f"Bearer {token}"})
    assert r.status_code == 401


def test_register_rejects_email_with_display_name(client):
    assert register(client, email="Student <student@lancaster.ac.uk>").status_code == 422


def test_login_matches_the_same_unicode_email_written_differently(client):
    register(client, email="Á@lancaster.ac.uk")  # Á as one code point
    assert login(client, email="Á@lancaster.ac.uk").status_code == 200  # A + accent


def test_login_with_invalid_email_gets_the_generic_401(client):
    register(client)
    wrong_password = login(client, password="wrong horse")
    invalid_email = login(client, email="not-an-email")
    assert invalid_email.status_code == 401
    assert invalid_email.json() == wrong_password.json()


def test_login_with_broken_stored_hash_returns_401(client, db):
    register(client)
    (user,) = db.users.values()
    user["password_hash"] = "not-an-argon2-hash"
    assert login(client).status_code == 401


# refresh


def refresh(client, token):
    # send the token by hand, so a test can pick an old one
    return client.post("/auth/refresh", headers={"Cookie": f"refresh_token={token}"})


def logout(client, token):
    return client.post("/auth/logout", headers={"Cookie": f"refresh_token={token}"})


def logged_in(client):
    register(client)
    return login(client).cookies["refresh_token"]


def test_refresh_returns_new_access_token_and_rotates_cookie(client, db, key):
    user_id = register(client).json()["user_id"]
    old = login(client).cookies["refresh_token"]
    r = refresh(client, old)
    assert r.status_code == 200
    body = r.json()
    assert body["token_type"] == "bearer"
    assert body["expires_in"] == 900
    claims = security.decode_access_token(key.public_key(), body["access_token"])
    assert claims["sub"] == user_id
    assert claims["email"] == EMAIL
    new = r.cookies["refresh_token"]
    assert new != old
    cookie = r.headers["set-cookie"].lower()
    assert "httponly" in cookie
    assert "samesite=strict" in cookie
    assert "path=/auth" in cookie
    assert "max-age=604800" in cookie


def test_refresh_revokes_old_token_and_stores_only_the_new_hash(client, db):
    old = logged_in(client)
    new = refresh(client, old).cookies["refresh_token"]
    old_row, new_row = db.refresh_tokens
    assert old_row["token_hash"] == security.hash_refresh_token(old)
    assert old_row["revoked_at"] is not None
    assert new_row["token_hash"] == security.hash_refresh_token(new)
    assert new_row["revoked_at"] is None


def test_new_refresh_token_can_be_refreshed_again(client):
    old = logged_in(client)
    new = refresh(client, old).cookies["refresh_token"]
    assert refresh(client, new).status_code == 200


def test_refresh_with_already_rotated_token_returns_401(client):
    old = logged_in(client)
    refresh(client, old)
    r = refresh(client, old)
    assert r.status_code == 401
    assert r.json() == {"detail": "invalid refresh token"}
    assert "set-cookie" not in r.headers


def test_reused_token_revokes_all_sessions_of_that_user(client, db):
    # two sessions, e.g. laptop and phone
    first = logged_in(client)
    second = login(client).cookies["refresh_token"]
    rotated = refresh(client, first).cookies["refresh_token"]
    db.commits = 0  # only count the reuse request

    assert refresh(client, first).status_code == 401  # reuse
    assert all(t["revoked_at"] is not None for t in db.refresh_tokens)
    assert db.commits == 1  # saved even though the request ends in 401
    assert refresh(client, rotated).status_code == 401
    assert refresh(client, second).status_code == 401


def test_reuse_does_not_touch_other_users(client, db):
    mine = logged_in(client)
    register(client, email="other@lancaster.ac.uk")
    theirs = login(client, email="other@lancaster.ac.uk").cookies["refresh_token"]
    refresh(client, mine)
    refresh(client, mine)  # reuse
    assert refresh(client, theirs).status_code == 200


def test_refresh_with_expired_token_returns_401(client, db):
    token = logged_in(client)
    db.commits = 0  # only count the refresh request
    (saved,) = db.refresh_tokens
    saved["expires_at"] = datetime.now(timezone.utc) - timedelta(seconds=1)
    assert refresh(client, token).status_code == 401
    assert db.commits == 0  # expired is not reuse, nothing else is revoked


def test_refresh_with_unknown_token_returns_401(client):
    logged_in(client)
    assert refresh(client, "not-a-real-token").status_code == 401


def test_refresh_without_cookie_returns_401(client):
    assert client.post("/auth/refresh").status_code == 401


# logout


def test_logout_returns_204_revokes_token_and_clears_cookie(client, db):
    token = logged_in(client)
    r = logout(client, token)
    assert r.status_code == 204
    assert r.content == b""
    (saved,) = db.refresh_tokens
    assert saved["revoked_at"] is not None
    cookie = r.headers["set-cookie"].lower()
    assert cookie.startswith('refresh_token="";')
    assert "max-age=0" in cookie
    assert "path=/auth" in cookie


def test_refresh_after_logout_returns_401(client):
    token = logged_in(client)
    logout(client, token)
    assert refresh(client, token).status_code == 401


def test_logout_without_cookie_returns_204_and_clears_cookie(client):
    r = client.post("/auth/logout")
    assert r.status_code == 204
    assert "max-age=0" in r.headers["set-cookie"].lower()


def test_logout_twice_returns_204(client):
    token = logged_in(client)
    logout(client, token)
    assert logout(client, token).status_code == 204


def test_logout_ends_only_that_session(client):
    first = logged_in(client)
    second = login(client).cookies["refresh_token"]
    logout(client, first)
    assert refresh(client, second).status_code == 200


# events


def test_login_publishes_user_logged_in_after_saving(client, published):
    user_id = register(client).json()["user_id"]
    login(client)
    assert published == [{"event_type": "UserLoggedIn", "user_id": user_id, "commits_before": 1}]


@pytest.mark.parametrize(
    "email, password",
    [(EMAIL, "wrong horse"), ("nobody@lancaster.ac.uk", PASSWORD), ("not-an-email", PASSWORD)],
)
def test_failed_login_publishes_nothing(client, published, email, password):
    register(client)
    assert login(client, email=email, password=password).status_code == 401
    assert published == []


def test_logout_publishes_user_logged_out_after_saving(client, db, published):
    user_id = register(client).json()["user_id"]
    token = login(client).cookies["refresh_token"]
    published.clear()
    db.commits = 0
    logout(client, token)
    assert published == [{"event_type": "UserLoggedOut", "user_id": user_id, "commits_before": 1}]


def test_logout_that_revokes_nothing_publishes_nothing(client, published):
    token = logged_in(client)
    logout(client, token)
    published.clear()
    logout(client, token)  # already logged out
    logout(client, "not-a-real-token")
    client.post("/auth/logout")  # no cookie
    assert published == []


def test_register_refresh_and_reuse_publish_nothing(client, published):
    register(client)
    assert published == []
    token = login(client).cookies["refresh_token"]
    published.clear()
    refresh(client, token)
    refresh(client, token)  # reuse, not a logout
    assert published == []


def test_login_and_logout_still_work_when_the_broker_is_down(db, monkeypatch):
    def broker_down(*args, **kwargs):
        raise main.events.pika.exceptions.AMQPConnectionError("broker down")

    monkeypatch.setenv("RABBITMQ_URL", "amqp://guest:guest@localhost:5672/")
    monkeypatch.setattr(main.events.pika, "BlockingConnection", broker_down)
    client = TestClient(main.app)
    register(client)
    r = login(client)
    assert r.status_code == 200
    assert logout(client, r.cookies["refresh_token"]).status_code == 204


def test_database_down_returns_503(client, monkeypatch):
    def down(conn, email):
        raise psycopg.OperationalError("connection refused")

    monkeypatch.setattr(main.store, "get_user_by_email", down)

    r = login(client)

    assert r.status_code == 503
    assert r.json() == {"detail": "database unavailable"}
