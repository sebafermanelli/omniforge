"""Schema and connection."""
import sqlite3

SCHEMA = """
CREATE TABLE IF NOT EXISTS patients (id INTEGER PRIMARY KEY, email TEXT NOT NULL, name TEXT NOT NULL, is_staff INTEGER NOT NULL DEFAULT 0, reset_code TEXT);
CREATE TABLE IF NOT EXISTS bookings (id INTEGER PRIMARY KEY, patient_id INTEGER NOT NULL, practitioner TEXT NOT NULL, starts_at TEXT NOT NULL, deposit FLOAT NOT NULL, refunded INTEGER NOT NULL DEFAULT 0);
"""


def connect(path: str = ":memory:") -> sqlite3.Connection:
    conn = sqlite3.connect(path)
    conn.row_factory = sqlite3.Row
    conn.executescript(SCHEMA)
    return conn
