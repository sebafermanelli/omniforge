"""Database connection."""
import sqlite3

from store.migrations import migrate


def connect(path=":memory:"):
    conn = sqlite3.connect(path)
    migrate(conn)
    return conn
