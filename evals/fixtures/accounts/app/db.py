"""Database access. Pass a file path to share the database between connections."""
import sqlite3

SCHEMA = """
CREATE TABLE IF NOT EXISTS users (
    id INTEGER PRIMARY KEY, email TEXT NOT NULL UNIQUE, name TEXT NOT NULL,
    password_hash TEXT NOT NULL DEFAULT '', is_admin INTEGER NOT NULL DEFAULT 0, plan TEXT NOT NULL DEFAULT 'free');
CREATE TABLE IF NOT EXISTS coupons (code TEXT PRIMARY KEY, max_uses INTEGER NOT NULL, used INTEGER NOT NULL DEFAULT 0);
CREATE TABLE IF NOT EXISTS redemptions (id INTEGER PRIMARY KEY, code TEXT NOT NULL, user_id INTEGER NOT NULL);
CREATE TABLE IF NOT EXISTS products (id INTEGER PRIMARY KEY, name TEXT NOT NULL, price_cents INTEGER NOT NULL);
"""


def connect(path: str = ":memory:") -> sqlite3.Connection:
    conn = sqlite3.connect(path)
    conn.row_factory = sqlite3.Row
    conn.executescript(SCHEMA)
    if conn.execute("SELECT COUNT(*) FROM users").fetchone()[0] == 0:
        conn.executemany("INSERT INTO users (email, name) VALUES (?, ?)",
                         [("ana@example.com", "Ana"), ("bruno@example.com", "Bruno"), ("carla@example.com", "Carla")])
        conn.executemany("INSERT INTO coupons (code, max_uses) VALUES (?, ?)", [("WELCOME", 2), ("LAUNCH", 100)])
        conn.executemany("INSERT INTO products (name, price_cents) VALUES (?, ?)", [("Mug", 1200), ("Poster", 2500)])
        conn.commit()
    return conn
