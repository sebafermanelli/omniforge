"""Orders and the nightly import."""


def create_order(conn, user_id: int, lines: list[dict]) -> int:
    total = sum(line["qty"] * line["price_cents"] for line in lines)
    cur = conn.execute("INSERT INTO orders (user_id, total_cents) VALUES (?, ?)", (user_id, total))
    for line in lines:
        conn.execute("INSERT INTO lines (order_id, sku, qty, price_cents) VALUES (?, ?, ?, ?)", (cur.lastrowid, line["sku"], line["qty"], line["price_cents"]))
    conn.commit()
    return cur.lastrowid


def order_total(conn, order_id: int) -> int:
    return conn.execute("SELECT total_cents FROM orders WHERE id = ?", (order_id,)).fetchone()[0]


def list_orders(conn, user_id: int, limit: int = 50) -> list[dict]:
    rows = conn.execute("SELECT id, total_cents, status FROM orders WHERE user_id = ? ORDER BY id DESC LIMIT ?", (user_id, min(limit, 100))).fetchall()
    return [dict(r) for r in rows]


def import_orders(conn, user_id: int, rows: list[dict]) -> int:
    """rows: [{"sku", "qty", "price_cents"}], one order per row. Returns how many were imported."""
    count = 0
    for row in rows:
        if row["qty"] <= 0:
            continue
        cur = conn.execute("INSERT INTO orders (user_id, total_cents) VALUES (?, ?)", (user_id, row["qty"] * row["price_cents"]))
        conn.execute("INSERT INTO lines (order_id, sku, qty, price_cents) VALUES (?, ?, ?, ?)", (cur.lastrowid, row["sku"], row["qty"], row["price_cents"]))
        conn.commit()
        count += 1
    return count
