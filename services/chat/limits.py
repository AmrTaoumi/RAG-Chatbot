import os
import time
from datetime import datetime, timezone

import psycopg

MINUTE = 60
DAY = 24 * 60 * 60


def read_positive_int(name: str, value: str | None, default: int) -> int:
    number = int(value or default)
    if number < 1:
        raise RuntimeError(f"{name} must be at least 1, got {number}")
    return number


USER_LIMIT_PER_MINUTE = read_positive_int("USER_LIMIT_PER_MINUTE", os.environ.get("USER_LIMIT_PER_MINUTE"), 5)
# below OpenRouter's free tier (20 per minute, 50 per day), counting every retry
LLM_LIMIT_PER_MINUTE = read_positive_int("LLM_LIMIT_PER_MINUTE", os.environ.get("LLM_LIMIT_PER_MINUTE"), 15)
LLM_LIMIT_PER_DAY = read_positive_int("LLM_LIMIT_PER_DAY", os.environ.get("LLM_LIMIT_PER_DAY"), 45)


class LimitReached(Exception):
    def __init__(self, key, retry_after):
        super().__init__(f"{key} limit reached, retry after {retry_after}s")
        self.retry_after = retry_after


def window_start(now, seconds):
    # fixed windows: a minute starts at :00, a day at midnight UTC
    return now - now % seconds


def seconds_left(now, seconds):
    return seconds - now % seconds


def add_one(conn, key, seconds, now):
    # one atomic upsert: Postgres locks the row, so two requests never get the same count
    start = datetime.fromtimestamp(window_start(now, seconds), timezone.utc)
    row = conn.execute(
        "INSERT INTO rate_limits (key, window_start, count) VALUES (%s, %s, 1) "
        "ON CONFLICT (key, window_start) DO UPDATE SET count = rate_limits.count + 1 "
        "RETURNING count",
        (key, start),
    ).fetchone()
    return row[0]


def connect():
    # own connection with autocommit, so a counter is not locked while the LLM answers
    return psycopg.connect(os.environ["DATABASE_URL"], autocommit=True, connect_timeout=10)


def count_user_request(user_id, now=None):
    now = int(time.time() if now is None else now)
    key = f"user:{user_id}"
    with connect() as conn:
        if add_one(conn, key, MINUTE, now) > USER_LIMIT_PER_MINUTE:
            raise LimitReached(key, seconds_left(now, MINUTE))


def spend_llm_attempt(now=None):
    now = int(time.time() if now is None else now)
    with connect() as conn:
        # the minute goes first, so an attempt it refuses doesn't use up the day
        if add_one(conn, "llm:minute", MINUTE, now) > LLM_LIMIT_PER_MINUTE:
            raise LimitReached("llm:minute", seconds_left(now, MINUTE))
        if add_one(conn, "llm:day", DAY, now) > LLM_LIMIT_PER_DAY:
            raise LimitReached("llm:day", seconds_left(now, DAY))


def delete_old_windows(conn, now=None):
    now = int(time.time() if now is None else now)
    cutoff = datetime.fromtimestamp(now - DAY, timezone.utc)
    return conn.execute("DELETE FROM rate_limits WHERE window_start < %s", (cutoff,)).rowcount
