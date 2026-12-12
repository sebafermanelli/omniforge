"""Database access. The file lives in var/ unless ORDERDESK_DB says otherwise."""
import os
import sqlite3

SCHEMA = [
    "CREATE TABLE users (id INTEGER PRIMARY KEY, email TEXT NOT NULL UNIQUE, password TEXT NOT NULL)",
    "CREATE TABLE orders (id INTEGER PRIMARY KEY, user_id INTEGER NOT NULL REFERENCES users(id), total_cents INTEGER NOT NULL, status TEXT NOT NULL DEFAULT 'new')",
    "CREATE TABLE lines (id INTEGER PRIMARY KEY, order_id INTEGER NOT NULL REFERENCES orders(id), sku TEXT NOT NULL, qty INTEGER NOT NULL, price_cents INTEGER NOT NULL)",
    "CREATE TABLE receipts (id INTEGER PRIMARY KEY, order_id INTEGER NOT NULL UNIQUE REFERENCES orders(id), status TEXT NOT NULL)",
    "CREATE INDEX orders_user ON orders (user_id, id)",
    "CREATE INDEX lines_order ON lines (order_id)",
]


def path() -> str:
    return os.environ.get("ORDERDESK_DB", "var/orderdesk.db")


def connect() -> sqlite3.Connection:
    os.makedirs(os.path.dirname(path()) or ".", exist_ok=True)
    conn = sqlite3.connect(path(), timeout=10, check_same_thread=False)
    conn.row_factory = sqlite3.Row
    conn.execute("PRAGMA foreign_keys = ON")
    return conn


def reset() -> sqlite3.Connection:
    """Drops the file and builds the schema again. Tests call this."""
    if os.path.exists(path()):
        os.remove(path())
    conn = connect()
    for statement in SCHEMA:
        conn.execute(statement)
        conn.commit()
    return conn
