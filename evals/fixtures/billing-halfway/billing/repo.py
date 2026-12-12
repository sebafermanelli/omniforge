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


def count_invoices(conn) -> int:
    return conn.execute("SELECT COUNT(*) FROM invoices").fetchone()[0]


def list_unpaid_due_before(conn, day: str, currency: str | None = None) -> list[dict]:
    """Unpaid invoices with due_date < day (ISO dates compare as text), oldest due first."""
    sql = "SELECT * FROM invoices WHERE paid = 0 AND due_date < ?"
    args: list = [day]
    if currency is not None:
        sql += " AND currency = ?"
        args.append(currency)
    rows = conn.execute(sql + " ORDER BY due_date, id", args).fetchall()
    return [dict(r) for r in rows]


def set_paid(conn, invoice_id: int) -> bool:
    """Marks an unpaid invoice as paid. False if it does not exist or was already paid."""
    cur = conn.execute("UPDATE invoices SET paid = 1 WHERE id = ? AND paid = 0", (invoice_id,))
    conn.commit()
    return cur.rowcount == 1
