"""Database access."""
import sqlite3

SCHEMA = """
CREATE TABLE IF NOT EXISTS posts (id INTEGER PRIMARY KEY, title TEXT NOT NULL, slug TEXT NOT NULL);
CREATE TABLE IF NOT EXISTS subscribers (id INTEGER PRIMARY KEY, email TEXT NOT NULL UNIQUE, name TEXT NOT NULL DEFAULT '');
CREATE TABLE IF NOT EXISTS orders (id INTEGER PRIMARY KEY, customer TEXT NOT NULL, total_cents INTEGER NOT NULL, created_at TEXT NOT NULL);
"""


def connect(path: str = ":memory:") -> sqlite3.Connection:
    conn = sqlite3.connect(path)
    conn.row_factory = sqlite3.Row
    conn.executescript(SCHEMA)
    if conn.execute("SELECT COUNT(*) FROM orders").fetchone()[0] == 0:
        conn.executemany("INSERT INTO orders (customer, total_cents, created_at) VALUES (?, ?, ?)",
                         [("Ana", 1200, "2026-02-27T18:05:00"), ("Bruno", 2500, "2026-03-02T09:30:00")])
        conn.executemany("INSERT INTO subscribers (email, name) VALUES (?, ?)",
                         [("ana@example.com", "Ana"), ("bruno@example.com", "Bruno")])
        conn.commit()
    return conn
