import logging
import os
import threading

import psycopg

import limits
import store
from limits import read_positive_int

logger = logging.getLogger(__name__)

# seconds between cleanups
INTERVAL = read_positive_int("CLEANUP_INTERVAL_SECONDS", os.environ.get("CLEANUP_INTERVAL_SECONDS"), 3600)


def run_once():
    # own connection, and only old rows, so /chat never waits on it
    try:
        with psycopg.connect(os.environ["DATABASE_URL"], autocommit=True, connect_timeout=10) as conn:
            windows = limits.delete_old_windows(conn)
            answers = store.delete_expired_cache(conn)
        logger.info("cleanup deleted %d old rate_limits rows and %d expired cached answers", windows, answers)
    except Exception as e:
        logger.error("cleanup failed, retrying in %ds: %r", INTERVAL, e)


def run(stop):
    # once at startup, then every INTERVAL
    while True:
        run_once()
        if stop.wait(INTERVAL):
            return


def start():
    stop = threading.Event()
    threading.Thread(target=run, args=(stop,), name="db-cleanup", daemon=True).start()
    return stop
