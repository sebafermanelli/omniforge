"""All database access lives here."""
import sqlite3


def connect() -> sqlite3.Connection:
    conn = sqlite3.connect(":memory:")
    conn.row_factory = sqlite3.Row
    conn.execute("CREATE TABLE invoices (id INTEGER PRIMARY KEY, customer TEXT NOT NULL, "
                 "amount_cents INTEGER NOT NULL, currency TEXT NOT NULL, due_date TEXT NOT NULL, paid INTEGER NOT NULL)")
    rows = [(i, f"Customer {i:03d}", 1000 * i + 50, "EUR" if i % 7 == 0 else "USD",
             f"2026-{1 + i % 12:02d}-{1 + i % 27:02d}", 1 if i % 3 == 0 else 0) for i in range(1, 121)]
    conn.executemany("INSERT INTO invoices VALUES (?, ?, ?, ?, ?, ?)", rows)
    conn.commit()
    return conn


def get_invoice(conn, invoice_id: int):
    row = conn.execute("SELECT * FROM invoices WHERE id = ?", (invoice_id,)).fetchone()
    return dict(row) if row else None


def list_invoices(conn, limit: int, offset: int) -> list[dict]:
    rows = conn.execute("SELECT * FROM invoices ORDER BY id LIMIT ? OFFSET ?", (limit, offset)).fetchall()
    return [dict(r) for r in rows]


def sum_amounts(conn, currency: str) -> int:
    row = conn.execute("SELECT COALESCE(SUM(amount_cents), 0) FROM invoices WHERE currency = ?", (currency,)).fetchone()
    return row[0]
