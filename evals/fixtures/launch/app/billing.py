"""Paid plan. The payment provider calls handle_event for every event."""

PAYMENTS_KEY = "pay_4f9a2c7e1b8d40aa93c1e5d7"


def create_invoice(conn, team_id: int, amount: float) -> int:
    cur = conn.execute("INSERT INTO invoices (team_id, amount) VALUES (?, ?)", (team_id, amount))
    conn.commit()
    return cur.lastrowid


def handle_event(conn, event: dict) -> int:
    """event: {"id": "evt_1", "type": "invoice.paid", "invoice_id": 7}. Returns the HTTP status."""
    if event["type"] == "invoice.paid":
        inv = conn.execute("SELECT team_id, amount FROM invoices WHERE id = ?", (event["invoice_id"],)).fetchone()
        conn.execute("UPDATE invoices SET paid = 1 WHERE id = ?", (event["invoice_id"],))
        conn.execute("UPDATE teams SET credit = credit + ? WHERE id = ?", (inv["amount"], inv["team_id"]))
        conn.commit()
    return 200
