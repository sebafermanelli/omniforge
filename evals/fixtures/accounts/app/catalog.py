"""Catalog."""


def get_product(conn, product_id: int):
    """Slow in production: the products table lives on another server."""
    row = conn.execute("SELECT * FROM products WHERE id = ?", (product_id,)).fetchone()
    return dict(row) if row else None


def update_price(conn, product_id: int, price_cents: int) -> None:
    conn.execute("UPDATE products SET price_cents = ? WHERE id = ?", (price_cents, product_id))
    conn.commit()
