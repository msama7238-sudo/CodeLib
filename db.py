"""Data-access layer: one SQLite connection per request, schema and seed on first run."""

import os
import sqlite3
from contextlib import contextmanager
from datetime import datetime

BASE_DIR = os.path.dirname(os.path.abspath(__file__))
DB_PATH = os.environ.get("CODELIB_DB", os.path.join(BASE_DIR, "codelib.db"))


def now():
    """Current local time as an ISO-ish string, second precision."""
    return datetime.now().replace(microsecond=0).strftime("%Y-%m-%d %H:%M:%S")


def connect():
    conn = sqlite3.connect(DB_PATH, timeout=10)
    conn.row_factory = sqlite3.Row
    conn.execute("PRAGMA foreign_keys = ON")
    return conn


@contextmanager
def connection():
    conn = connect()
    try:
        yield conn
        conn.commit()
    finally:
        conn.close()


def init_db():
    """Create the schema if needed and load the sample data once."""
    fresh = not os.path.exists(DB_PATH)
    with connection() as conn:
        with open(os.path.join(BASE_DIR, "schema.sql"), "r", encoding="utf-8") as fh:
            conn.executescript(fh.read())
        empty = conn.execute("SELECT COUNT(*) AS c FROM users").fetchone()["c"] == 0
        if fresh or empty:
            import seed
            seed.seed(conn)
