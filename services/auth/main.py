import logging
import os
import sys
from contextlib import asynccontextmanager

import jwt
import psycopg
from cryptography.hazmat.primitives import serialization
from cryptography.hazmat.primitives.asymmetric import rsa
from fastapi import Cookie, Depends, FastAPI, HTTPException, Response
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import JSONResponse
from fastapi.security import HTTPAuthorizationCredentials, HTTPBearer
from psycopg.rows import dict_row
from pydantic import BaseModel, Field, field_validator

import events
import security
import store

logging.basicConfig(
    stream=sys.stdout,
    level=logging.INFO,
    format='{"time": "%(asctime)s", "level": "%(levelname)s", "message": "%(message)s"}',
)
logging.getLogger("pika").setLevel(logging.WARNING)
logger = logging.getLogger(__name__)


def parse_origins(raw: str | None) -> list[str]:
    origins = [o.strip().rstrip("/") for o in (raw or "").split(",") if o.strip()]
    if "*" in origins:
        raise RuntimeError("CORS_ALLOWED_ORIGINS must list explicit origins, '*' is not allowed")
    if not origins:
        raise RuntimeError("CORS_ALLOWED_ORIGINS is not set")
    return origins


ALLOWED_ORIGINS = parse_origins(os.getenv("CORS_ALLOWED_ORIGINS"))
logger.info("CORS allowed origins: %s", ALLOWED_ORIGINS)

MIN_KEY_BITS = 2048


def load_private_key(path: str | None) -> rsa.RSAPrivateKey:
    if not path:
        raise RuntimeError("JWT_PRIVATE_KEY_PATH is not set")
    try:
        with open(path, "rb") as f:
            key = serialization.load_pem_private_key(f.read(), password=None)
    except OSError as e:
        raise RuntimeError(f"cannot read JWT private key at {path}: {e.strerror}") from e
    except (ValueError, TypeError) as e:
        raise RuntimeError(f"JWT private key at {path} is not a valid unencrypted PEM private key") from e
    if not isinstance(key, rsa.RSAPrivateKey):
        raise RuntimeError(f"JWT private key at {path} is not an RSA key")
    if key.key_size < MIN_KEY_BITS:
        raise RuntimeError(f"JWT private key at {path} must be at least {MIN_KEY_BITS} bits")
    return key


@asynccontextmanager
async def lifespan(app):
    app.state.private_key = load_private_key(os.getenv("JWT_PRIVATE_KEY_PATH"))
    logger.info("JWT private key loaded")
    with psycopg.connect(os.environ["DATABASE_URL"], connect_timeout=10) as conn:
        store.ensure_tables(conn)
    logger.info("auth tables ready")
    yield


class RegisterRequest(BaseModel):
    email: str = Field(max_length=254)
    password: str = Field(min_length=8, max_length=128)

    @field_validator("email")
    @classmethod
    def normalize_email(cls, value):
        email = security.normalize_email(value)
        if email is None:
            raise ValueError("not a valid email address")
        return email


class LoginRequest(BaseModel):  # a bad login always gets 401
    email: str = Field(max_length=254)
    password: str = Field(max_length=128)


def get_conn():
    with psycopg.connect(os.environ["DATABASE_URL"], row_factory=dict_row, connect_timeout=10) as conn:
        yield conn


app = FastAPI(lifespan=lifespan)


@app.exception_handler(psycopg.OperationalError)
def database_unavailable(request, error):
    logger.error("database unavailable error=%s", error)
    return JSONResponse(status_code=503, content={"detail": "database unavailable"})


app.add_middleware(
    CORSMiddleware,
    allow_origins=ALLOWED_ORIGINS,
    allow_credentials=True,
    allow_methods=["GET", "POST"],
    allow_headers=["Authorization", "Content-Type"],
)


def database_ok():
    try:
        with psycopg.connect(os.environ["DATABASE_URL"], connect_timeout=2) as conn:
            conn.execute("SELECT 1")
        return True
    except psycopg.Error:
        return False


@app.get("/health", summary="Health check: database")
def health(response: Response):
    # 503 when Postgres is down so the compose healthcheck sees it
    database = "ok" if database_ok() else "unavailable"
    if database != "ok":
        response.status_code = 503
    return {"status": "ok" if database == "ok" else "unavailable", "database": database}


@app.post("/auth/register", status_code=201)
def register(body: RegisterRequest, conn=Depends(get_conn)):
    email = body.email
    user_id = store.create_user(conn, email, security.hash_password(body.password))
    if user_id is None:
        raise HTTPException(409, "email already registered")
    logger.info("user registered: %s", user_id)
    return {"user_id": user_id, "email": email}


INVALID_LOGIN = "invalid email or password"
INVALID_REFRESH = "invalid refresh token"

REFRESH_COOKIE = "refresh_token"
REFRESH_COOKIE_PATH = "/auth"


def set_refresh_cookie(response, token):
    response.set_cookie(
        key=REFRESH_COOKIE,
        value=token,
        httponly=True,
        samesite="strict",
        path=REFRESH_COOKIE_PATH,
        max_age=security.REFRESH_TOKEN_SECONDS,
    )


def token_response(user):
    return {
        "access_token": security.create_access_token(app.state.private_key, user["id"], user["email"]),
        "token_type": "bearer",
        "expires_in": security.ACCESS_TOKEN_SECONDS,
    }


bearer = HTTPBearer(auto_error=False)


def unauthorized(detail):
    return HTTPException(401, detail, headers={"WWW-Authenticate": "Bearer"})


@app.get("/auth/me")
def me(credentials: HTTPAuthorizationCredentials | None = Depends(bearer), conn=Depends(get_conn)):
    # 1 no token sent
    if credentials is None:
        raise unauthorized("not authorized")
    # 2 check the signature, the expiry and the required fields
    try:
        claims = security.decode_access_token(app.state.private_key.public_key(), credentials.credentials)
    except jwt.InvalidTokenError:
        raise unauthorized("invalid token")

    # 3 find the user the token belongs to
    user = store.get_user_by_id(conn, claims["sub"])
    if user is None:
        raise unauthorized("invalid token")
    return {"user_id": user["id"], "email": user["email"]}


@app.post("/auth/login")
def login(body: LoginRequest, response: Response, conn=Depends(get_conn)):
    # 1 check email plus password
    email = security.normalize_email(body.email)
    user = store.get_user_by_email(conn, email) if email else None
    password_hash = user["password_hash"] if user else security.DUMMY_HASH
    valid = security.verify_password(password_hash, body.password)
    if user is None or not valid:
        raise HTTPException(401, INVALID_LOGIN)

    # 2 make the refresh token, save only its hash
    refresh_token, refresh_hash = security.new_refresh_token()
    store.save_refresh_token(conn, user["id"], refresh_hash, security.refresh_expiry())
    conn.commit()  # save before publishing the event

    # 3 give the refresh token to the browser in a cookie, the access token in the body
    set_refresh_cookie(response, refresh_token)
    tokens = token_response(user)
    logger.info("user logged in: %s", user["id"])

    # 4 publish the event last
    events.publish_user_event(events.USER_LOGGED_IN, user["id"])
    return tokens


@app.post("/auth/refresh")
def refresh(
    response: Response,
    refresh_token: str | None = Cookie(default=None),
    conn=Depends(get_conn),
):
    if not refresh_token:
        raise HTTPException(401, INVALID_REFRESH)

    old_hash = security.hash_refresh_token(refresh_token)
    new_token, new_hash = security.new_refresh_token()
    user_id = store.rotate_refresh_token(conn, old_hash, new_hash, security.refresh_expiry())

    if user_id is None:
        saved = store.get_refresh_token(conn, old_hash)
        if saved is not None and saved["revoked_at"] is not None:
            store.revoke_all_refresh_tokens(conn, saved["user_id"])
            conn.commit()
            logger.warning("refresh token reused, all sessions revoked for user: %s", saved["user_id"])
        raise HTTPException(401, INVALID_REFRESH)

    user = store.get_user_by_id(conn, user_id)
    if user is None:
        raise HTTPException(401, INVALID_REFRESH)

    set_refresh_cookie(response, new_token)
    logger.info("refresh token rotated for user: %s", user_id)
    return token_response(user)


@app.post("/auth/logout", status_code=204)
def logout(
    response: Response,
    refresh_token: str | None = Cookie(default=None),
    conn=Depends(get_conn),
):

    if refresh_token:
        user_id = store.revoke_refresh_token(conn, security.hash_refresh_token(refresh_token))
        # None means nothing was revoked
        if user_id is not None:
            conn.commit()
            logger.info("user logged out: %s", user_id)
            events.publish_user_event(events.USER_LOGGED_OUT, user_id)
    response.delete_cookie(
        key=REFRESH_COOKIE,
        httponly=True,
        samesite="strict",
        path=REFRESH_COOKIE_PATH,
    )
