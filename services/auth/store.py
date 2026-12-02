import uuid
import security

def create_user(conn, email, password_hash):
    row = conn.execute(
        "INSERT INTO users (id, email, password_hash) VALUES (%s, %s, %s) "
        "ON CONFLICT (email) DO NOTHING RETURNING id",
        (str(uuid.uuid4()), email, password_hash),
    ).fetchone()
    return row["id"] if row else None


def get_user_by_email(conn, email):
    return conn.execute(
        "SELECT id, email, password_hash FROM users WHERE email = %s",
        (email,),
    ).fetchone()


def get_user_by_id(conn, user_id):
    return conn.execute(
        "SELECT id, email FROM users WHERE id = %s",
        (user_id,),
    ).fetchone()


def save_refresh_token(conn, user_id, token_hash, expires_at):
    conn.execute(
        "INSERT INTO refresh_tokens (id, user_id, token_hash, expires_at) VALUES (%s, %s, %s, %s)",
        (str(uuid.uuid4()), user_id, token_hash, expires_at),
    )


def get_refresh_token(conn, token_hash):
    return conn.execute(
        "SELECT user_id, expires_at, revoked_at FROM refresh_tokens WHERE token_hash = %s",
        (token_hash,),
    ).fetchone()


def rotate_refresh_token(conn, old_hash, new_hash, expires_at):
    # revoke the old token only if it is still active,
    # so two requests with the same token cannot both get a new one
    row = conn.execute(
        "UPDATE refresh_tokens SET revoked_at = now() "
        "WHERE token_hash = %s AND revoked_at IS NULL AND expires_at > now() "
        "RETURNING user_id",
        (old_hash,),
    ).fetchone()
    if row is None:
        return None
    save_refresh_token(conn, row["user_id"], new_hash, expires_at)
    return row["user_id"]


def revoke_refresh_token(conn, token_hash):
    row = conn.execute(
        "UPDATE refresh_tokens SET revoked_at = now() "
        "WHERE token_hash = %s AND revoked_at IS NULL RETURNING user_id",
        (token_hash,),
    ).fetchone()
    return row["user_id"] if row else None


def revoke_all_refresh_tokens(conn, user_id):
    conn.execute(
        "UPDATE refresh_tokens SET revoked_at = now() WHERE user_id = %s AND revoked_at IS NULL",
        (user_id,),
    )

TABLES = [
    """
    CREATE TABLE IF NOT EXISTS users (
        id            TEXT PRIMARY KEY,
        email         TEXT NOT NULL UNIQUE,
        password_hash TEXT NOT NULL,
        created_at    TIMESTAMPTZ NOT NULL DEFAULT now()
    )
    """,

    """
    CREATE TABLE IF NOT EXISTS refresh_tokens (
        id         TEXT PRIMARY KEY,
        user_id    TEXT NOT NULL REFERENCES users(id),
        token_hash TEXT NOT NULL UNIQUE,
        expires_at TIMESTAMPTZ NOT NULL,
        revoked_at TIMESTAMPTZ,
        created_at TIMESTAMPTZ NOT NULL DEFAULT now()
    )
    """,
    "CREATE INDEX IF NOT EXISTS refresh_tokens_user_id_idx ON refresh_tokens (user_id)",
]


def ensure_tables(conn):
    for sql in TABLES:
        conn.execute(sql)
