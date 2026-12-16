import hashlib
import secrets
import time
import uuid
from datetime import datetime, timedelta, timezone

import jwt

# Argon2 mixes a random salt into each hash,
# so the same password gives a different hash every time
from argon2 import PasswordHasher
from argon2.exceptions import InvalidHashError, VerificationError
from cryptography.hazmat.primitives import serialization
from email_validator import EmailNotValidError, validate_email

ACCESS_TOKEN_SECONDS = 900
REFRESH_TOKEN_DAYS = 7
REFRESH_TOKEN_SECONDS = REFRESH_TOKEN_DAYS * 24 * 3600  # cookie max_age needs seconds

_hasher = PasswordHasher()

# used when the email is unknown, so login takes the same time either way
DUMMY_HASH = _hasher.hash("not-a-real-password")


def hash_password(password):
    return _hasher.hash(password)


def verify_password(password_hash, password):
    try:
        return _hasher.verify(password_hash, password)
    except (VerificationError, InvalidHashError):
        return False


def normalize_email(email):
    try:
        return validate_email(email, check_deliverability=False).normalized.lower()
    except EmailNotValidError:
        return None


def key_id(public_key):
    der = public_key.public_bytes(
        serialization.Encoding.DER,
        serialization.PublicFormat.SubjectPublicKeyInfo,
    )
    return hashlib.sha256(der).hexdigest()[:16]


def create_access_token(private_key, user_id, email):
    now = int(time.time())
    payload = {
        "sub": user_id,
        "email": email,
        "iat": now,
        "exp": now + ACCESS_TOKEN_SECONDS,
        "jti": str(uuid.uuid4()),
    }
    kid = key_id(private_key.public_key())
    return jwt.encode(payload, private_key, algorithm="RS256", headers={"kid": kid})


def decode_access_token(public_key, token):  # checks the signature with the public key and returns the payload
    return jwt.decode(
        token,
        public_key,
        algorithms=["RS256"],
        options={"require": ["sub", "exp", "iat", "jti"]},
    )


def hash_refresh_token(token):
    return hashlib.sha256(
        token.encode()
    ).hexdigest()  # SHA-256 is fast and always gives the same hash for a token, so it can be looked up


def new_refresh_token():
    token = secrets.token_urlsafe(32)
    return token, hash_refresh_token(token)  # the token for the user, the hash for the database


def refresh_expiry():
    return datetime.now(timezone.utc) + timedelta(days=REFRESH_TOKEN_DAYS)
