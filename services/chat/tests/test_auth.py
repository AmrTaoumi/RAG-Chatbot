import base64
import json

import pytest
from fastapi import Depends, FastAPI
from fastapi.testclient import TestClient

from auth import get_user_id
from tests.tokens import OTHER_KEY, TEST_KEY, bearer, make_token

app = FastAPI()
app.state.public_key = TEST_KEY.public_key()


@app.post("/whoami")
def whoami(body: dict, user_id: str = Depends(get_user_id)):
    return {"user_id": user_id}


client = TestClient(app)


def whoami_with(headers, body=None):
    return client.post("/whoami", json=body or {}, headers=headers)


def tamper(token):
    header, payload, signature = token.split(".")
    data = json.loads(base64.urlsafe_b64decode(payload + "=="))
    data["sub"] = "someone-else"
    new_payload = base64.urlsafe_b64encode(json.dumps(data).encode()).decode().rstrip("=")
    return f"{header}.{new_payload}.{signature}"


def test_valid_token_sets_user_id_from_sub():
    r = whoami_with(bearer(make_token(sub="user-42")))
    assert r.status_code == 200
    assert r.json() == {"user_id": "user-42"}


def test_missing_header_is_401():
    r = whoami_with({})
    assert r.status_code == 401
    assert r.headers["WWW-Authenticate"] == "Bearer"


def test_wrong_scheme_is_401():
    r = whoami_with({"Authorization": f"Basic {make_token()}"})
    assert r.status_code == 401


def test_expired_token_is_401():
    r = whoami_with(bearer(make_token(expires_in=-10)))
    assert r.status_code == 401


def test_tampered_token_is_401():
    r = whoami_with(bearer(tamper(make_token())))
    assert r.status_code == 401


def test_token_signed_with_wrong_key_is_401():
    r = whoami_with(bearer(make_token(key=OTHER_KEY)))
    assert r.status_code == 401


def test_alg_none_token_is_401():
    r = whoami_with(bearer(make_token(key=None, algorithm="none")))
    assert r.status_code == 401


def test_hs256_token_is_401():
    r = whoami_with(bearer(make_token(key="a-shared-secret-that-is-long-enough", algorithm="HS256")))
    assert r.status_code == 401


@pytest.mark.parametrize("claim", ["sub", "exp", "iat", "jti"])
def test_missing_claim_is_401(claim):
    r = whoami_with(bearer(make_token(drop=claim)))
    assert r.status_code == 401


def test_missing_kid_is_401():
    r = whoami_with(bearer(make_token(kid=None)))
    assert r.status_code == 401


def test_wrong_kid_is_401():
    r = whoami_with(bearer(make_token(kid="wrong")))
    assert r.status_code == 401


def test_garbage_token_is_401():
    r = whoami_with(bearer("not-a-jwt"))
    assert r.status_code == 401


def test_user_id_in_body_is_ignored():
    r = whoami_with(bearer(make_token(sub="user-1")), body={"user_id": "admin"})
    assert r.status_code == 200
    assert r.json() == {"user_id": "user-1"}
