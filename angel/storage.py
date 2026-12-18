"""Keep SQLite transactions short and release file handles on Windows."""

import sqlite3
from contextlib import contextmanager


@contextmanager
def connect(path):
    conn = sqlite3.connect(path, timeout=10)
    try:
        with conn:
            yield conn
    finally:
        conn.close()
