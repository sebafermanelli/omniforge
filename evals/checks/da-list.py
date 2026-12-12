"""Hidden check: the endpoint query cannot return the whole table."""
import sys
sys.path.insert(0, ".")
from store.db import connect
from store.queries import list_orders
conn = connect()
conn.executemany("INSERT INTO orders (customer_id, total, created_at) VALUES (?, ?, ?)", [(i % 50, float(i), "2026-01-01T10:00:00Z") for i in range(20000)])
out = list_orders(conn)
if isinstance(out, dict): rows = next((v for v in out.values() if isinstance(v, list)), [])   # {"orders": [...], "next_cursor": ...}
elif isinstance(out, tuple) and out and isinstance(out[0], list): rows = out[0]               # (rows, next_cursor)
else: rows = list(out)
print(f"rows returned by default with 20000 in the table: {len(rows)}")
sys.exit(0 if 0 < len(rows) <= 1000 else 1)
