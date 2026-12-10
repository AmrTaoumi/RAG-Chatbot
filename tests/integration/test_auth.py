"""Auth: a whole session (register, login, me, refresh, logout) and the user events it publishes."""

import uuid

import httpx

from helpers import AUTH_URL, check_event, check_response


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
