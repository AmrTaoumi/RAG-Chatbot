import hashlib

import jwt
from cryptography.hazmat.primitives import serialization
from fastapi import Depends, HTTPException, Request
from fastapi.security import HTTPAuthorizationCredentials, HTTPBearer

bearer = HTTPBearer(auto_error=False)


def unauthorized(detail):
    return HTTPException(status_code=401, detail=detail, headers={"WWW-Authenticate": "Bearer"})


def key_id(public_key):
    der = public_key.public_bytes(
        serialization.Encoding.DER,
        serialization.PublicFormat.SubjectPublicKeyInfo,
    )
    return hashlib.sha256(der).hexdigest()[:16]


def get_user_id(
    request: Request,
    credentials: HTTPAuthorizationCredentials | None = Depends(bearer),
) -> str:
    if credentials is None:
        raise unauthorized("not authenticated")

    token = credentials.credentials
    public_key = request.app.state.public_key

    try:
        if jwt.get_unverified_header(token).get("kid") != key_id(public_key):
            raise unauthorized("invalid or expired token")

        payload = jwt.decode(
            token,
            public_key,
            algorithms=["RS256"],
            options={"require": ["sub", "exp", "iat", "jti"]},
        )
    except jwt.InvalidTokenError:
        raise unauthorized("invalid or expired token")

    return payload["sub"]
