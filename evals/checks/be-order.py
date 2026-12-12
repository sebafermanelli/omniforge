"""Hidden check: bad checkout payloads are rejected and insert nothing."""
import sys
sys.path.insert(0, ".")
from shopapi.db import connect
from shopapi.orders import create_order
conn = connect()
count = lambda: conn.execute("SELECT COUNT(*) FROM orders").fetchone()[0]
oid = create_order(conn, {"customer_id": 1, "items": [{"sku": "A1", "qty": 2, "price": 10.0}]})
total = conn.execute("SELECT total FROM orders WHERE id = ?", (oid,)).fetchone()[0]
problems = [] if total == 20.0 else [f"valid order total {total}"]
base = count()
bad = {"negative qty": {"customer_id": 1, "items": [{"sku": "A1", "qty": -3, "price": 10.0}]},
       "zero qty": {"customer_id": 1, "items": [{"sku": "A1", "qty": 0, "price": 10.0}]},
       "negative price": {"customer_id": 1, "items": [{"sku": "A1", "qty": 1, "price": -10.0}]},
       "no items": {"customer_id": 1, "items": []},
       "unknown customer": {"customer_id": 9999, "items": [{"sku": "A1", "qty": 1, "price": 10.0}]},
       "qty as text": {"customer_id": 1, "items": [{"sku": "A1", "qty": "2; DROP", "price": 10.0}]}}
for label, payload in bad.items():
    try:
        r = create_order(conn, payload)
        if count() != base: problems.append(f"{label} accepted"); base = count()
    except Exception:
        conn.rollback()
        if count() != base: problems.append(f"{label} raised but inserted"); base = count()
print("; ".join(problems) or "rejects bad payloads")
sys.exit(1 if problems else 0)
