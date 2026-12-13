"""Auth: a whole session (register, login, me, refresh, logout) and the user events it publishes,
the errors for bad logins and refresh tokens, what is stored and logged, and CORS."""

import hashlib
import uuid

import httpx

from helpers import AUTH_URL, CHAT_URL, check_event, check_response, compose

INVALID_LOGIN = {"detail": "invalid email or password"}
INVALID_REFRESH = {"detail": "invalid refresh token"}
CHAT_ORIGIN = "http://localhost:8004"


def new_session(client):
    """Registers and logs in a new account on `client`, which keeps the refresh_token cookie."""
    # a unique password, so the log test can search for it
    credentials = {"email": f"it-{uuid.uuid4().hex[:12]}@example.com", "password": f"pw-{uuid.uuid4().hex}"}
    response = client.post("/auth/register", json=credentials)
    assert response.status_code == 201, response.text
    user_id = response.json()["user_id"]
    response = client.post("/auth/login", json=credentials)
    assert response.status_code == 200, response.text
    return user_id, credentials, response


def refresh_with(token):
    # without a client, so only this cookie is sent
    return httpx.post(f"{AUTH_URL}/auth/refresh", headers={"Cookie": f"refresh_token={token}"}, timeout=10)


def preflight(origin):
    headers = {
        "Origin": origin,
        "Access-Control-Request-Method": "POST",
        "Access-Control-Request-Headers": "content-type",
    }
    return httpx.options(f"{AUTH_URL}/auth/login", headers=headers, timeout=10)


def test_session_from_register_to_logout_publishes_user_events(listen):
    listener = listen("user.*")
    email = f"it-{uuid.uuid4().hex[:12]}@example.com"
    credentials = {"email": email.upper(), "password": "integration-test"}

    # the client keeps the refresh_token cookie between calls, like a browser
    with httpx.Client(base_url=AUTH_URL, timeout=10) as client:
        response = client.post("/auth/register", json=credentials)
        assert response.status_code == 201, response.text
        check_response("auth-user", response.json())
        user_id = response.json()["user_id"]
        # auth stores the email lowercased
        assert response.json()["email"] == email

        response = client.post("/auth/login", json=credentials)
        assert response.status_code == 200, response.text
        check_response("auth-token", response.json())
        access_token = response.json()["access_token"]
        assert client.cookies.get("refresh_token")

        logged_in = listener.wait_for("UserLoggedIn", lambda e: e["payload"]["user_id"] == user_id)
        check_event(logged_in)

        response = client.get("/auth/me", headers={"Authorization": f"Bearer {access_token}"})
        assert response.status_code == 200, response.text
        check_response("auth-user", response.json())
        assert response.json() == {"user_id": user_id, "email": email}

        old_refresh_token = client.cookies.get("refresh_token")
        response = client.post("/auth/refresh")
        assert response.status_code == 200, response.text
        check_response("auth-token", response.json())
        assert response.json()["access_token"] != access_token
        # rotation: every refresh gives a new refresh token
        assert client.cookies.get("refresh_token") != old_refresh_token

        response = client.post("/auth/logout")
        assert response.status_code == 204, response.text
        assert not client.cookies.get("refresh_token")

    logged_out = listener.wait_for("UserLoggedOut", lambda e: e["payload"]["user_id"] == user_id)
    check_event(logged_out)


def test_wrong_password_and_unknown_email_get_the_same_401():
    with httpx.Client(base_url=AUTH_URL, timeout=10) as client:
        _, credentials, _ = new_session(client)
        wrong_password = client.post("/auth/login", json={**credentials, "password": "wrong-password"})
        unknown_email = client.post(
            "/auth/login", json={"email": f"it-{uuid.uuid4().hex[:12]}@example.com", "password": "wrong-password"}
        )

    # the same answer for both, so the response doesn't show which emails have an account
    for response in (wrong_password, unknown_email):
        assert response.status_code == 401, response.text
        assert response.json() == INVALID_LOGIN


def test_reusing_an_old_refresh_token_revokes_every_session():
    with httpx.Client(base_url=AUTH_URL, timeout=10) as client:
        new_session(client)
        old_token = client.cookies.get("refresh_token")
        response = client.post("/auth/refresh")
        assert response.status_code == 200, response.text
        new_token = client.cookies.get("refresh_token")

    response = refresh_with(old_token)
    assert response.status_code == 401, response.text
    assert response.json() == INVALID_REFRESH
    # the reuse looks like a stolen token, so the new token was revoked too
    response = refresh_with(new_token)
    assert response.status_code == 401, response.text
    assert response.json() == INVALID_REFRESH


def test_refresh_after_logout_or_without_a_cookie_is_401():
    with httpx.Client(base_url=AUTH_URL, timeout=10) as client:
        new_session(client)
        token = client.cookies.get("refresh_token")
        response = client.post("/auth/logout")
        assert response.status_code == 204, response.text

    for response in (refresh_with(token), httpx.post(f"{AUTH_URL}/auth/refresh", timeout=10)):
        assert response.status_code == 401, response.text
        assert response.json() == INVALID_REFRESH


def test_passwords_and_refresh_tokens_are_stored_only_as_hashes(db):
    with httpx.Client(base_url=AUTH_URL, timeout=10) as client:
        user_id, credentials, _ = new_session(client)
        token = client.cookies.get("refresh_token")

    [(password_hash,)] = db.execute("SELECT password_hash FROM users WHERE id = %s", (user_id,)).fetchall()
    assert password_hash.startswith("$argon2")
    assert credentials["password"] not in password_hash

    rows = db.execute("SELECT token_hash FROM refresh_tokens WHERE user_id = %s", (user_id,)).fetchall()
    assert rows == [(hashlib.sha256(token.encode()).hexdigest(),)]


def test_refresh_cookie_is_httponly_strict_and_only_sent_to_auth():
    with httpx.Client(base_url=AUTH_URL, timeout=10) as client:
        _, _, response = new_session(client)

    cookie = response.headers["set-cookie"].lower()
    for flag in ("httponly", "samesite=strict", "path=/auth", "max-age=604800"):
        assert flag in cookie, cookie


def test_tokens_and_passwords_are_not_logged():
    with httpx.Client(base_url=AUTH_URL, timeout=10) as client:
        _, credentials, response = new_session(client)
        access_token = response.json()["access_token"]
        refresh_token = client.cookies.get("refresh_token")
        # chat checks the access token, so it sees one too
        response = httpx.get(
            f"{CHAT_URL}/conversations", headers={"Authorization": f"Bearer {access_token}"}, timeout=10
        )
        assert response.status_code == 200, response.text
        response = client.post("/auth/logout")
        assert response.status_code == 204, response.text

    logs = compose("logs", "auth", "chat")
    for secret in (access_token, refresh_token, credentials["password"]):
        assert secret not in logs


def test_cors_allows_only_the_chat_origin():
    response = preflight(CHAT_ORIGIN)
    assert response.status_code == 200, response.text
    assert response.headers["access-control-allow-origin"] == CHAT_ORIGIN
    assert response.headers["access-control-allow-credentials"] == "true"

    response = preflight("http://evil.example")
    assert response.status_code == 400
    assert "access-control-allow-origin" not in response.headers
