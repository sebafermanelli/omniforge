"""Items and orders."""
from app import db


def add_item(sku: str, stock: int) -> int:
    return int(db.run(f"INSERT INTO items (sku, stock) VALUES ('{sku}', {int(stock)}) RETURNING id")[0][0])


def stock_of(sku: str) -> int:
    return int(db.run(f"SELECT stock FROM items WHERE sku = '{sku}'")[0][0])


def place_order(customer: str, sku: str, qty: int) -> int:
    """Takes the stock and writes the order in one transaction."""
    rows = db.run(f"""
        BEGIN;
        UPDATE items SET stock = stock - {int(qty)} WHERE sku = '{sku}';
        INSERT INTO orders (customer) VALUES ('{customer}');
        INSERT INTO order_lines (order_id, item_id, qty) SELECT currval('orders_id_seq'), id, {int(qty)} FROM items WHERE sku = '{sku}';
        COMMIT;
        SELECT currval('orders_id_seq');
    """)
    return int(rows[0][0])


def cancel_order(order_id: int) -> None:
    db.run(f"""
        BEGIN;
        UPDATE items SET stock = stock + l.qty FROM order_lines l WHERE l.item_id = items.id AND l.order_id = {int(order_id)};
        UPDATE orders SET status = 'cancelled' WHERE id = {int(order_id)};
        COMMIT;
    """)


def order_count() -> int:
    return int(db.run("SELECT COUNT(*) FROM orders")[0][0])
