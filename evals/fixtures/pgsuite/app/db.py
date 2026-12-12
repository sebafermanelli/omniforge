"""Runs SQL through psql. Connection settings come from the PG* environment variables."""
import os
import subprocess

SCHEMA = """
DROP TABLE IF EXISTS order_lines, orders, items;
CREATE TABLE items (id serial PRIMARY KEY, sku text NOT NULL UNIQUE, stock integer NOT NULL CHECK (stock >= 0));
CREATE TABLE orders (id serial PRIMARY KEY, customer text NOT NULL, status text NOT NULL DEFAULT 'new');
CREATE TABLE order_lines (order_id integer NOT NULL REFERENCES orders(id) ON DELETE CASCADE, item_id integer NOT NULL REFERENCES items(id), qty integer NOT NULL CHECK (qty > 0));
"""


def database() -> str:
    return os.environ.get("PGDATABASE", "stockroom")


def run(sql: str, dbname: str | None = None) -> list[list[str]]:
    """Runs sql in one session and returns the rows of the last statement, as text."""
    result = subprocess.run(
        ["psql", "-X", "-q", "-t", "-A", "-F", "\t", "-v", "ON_ERROR_STOP=1", "-d", dbname or database(), "-c", sql],
        capture_output=True, text=True,
    )
    if result.returncode != 0:
        raise RuntimeError(result.stderr.strip())
    return [line.split("\t") for line in result.stdout.splitlines() if line]


def reset() -> None:
    """Creates the database if it is missing and rebuilds the tables."""
    if not run(f"SELECT 1 FROM pg_database WHERE datname = '{database()}'", dbname="postgres"):
        run(f'CREATE DATABASE "{database()}"', dbname="postgres")
    run(SCHEMA)
