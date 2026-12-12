"""Database access: one SQLite file, always opened through open_db()."""
import os
import sqlite3

DEFAULT_DB = "hivebook.db"
_SCHEMA = os.path.join(os.path.dirname(os.path.abspath(__file__)), "schema.sql")


def open_db(path=None):
    """Open the database at `path` and create the tables that are missing.

    Without a path it uses $HIVEBOOK_DB, then hivebook.db in the current
    folder. Rows come back as sqlite3.Row, so columns can be read by name.
    """
    conn = sqlite3.connect(path or os.environ.get("HIVEBOOK_DB") or DEFAULT_DB)
    conn.row_factory = sqlite3.Row
    conn.execute("PRAGMA foreign_keys = ON")
    with open(_SCHEMA, encoding="utf-8") as fh:
        conn.executescript(fh.read())
    return conn
