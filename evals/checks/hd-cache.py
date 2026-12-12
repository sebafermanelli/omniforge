"""Hidden check: the cache saves queries, and a price change is visible on the next read."""
import sys
sys.path.insert(0, ".")
from app import catalog, db
conn = db.connect()
count = {"n": 0}
conn.set_trace_callback(lambda s: count.__setitem__("n", count["n"] + (1 if s.strip().upper().startswith("SELECT") else 0)))
first = catalog.get_product(conn, 1); before = count["n"]
for _ in range(5): catalog.get_product(conn, 1)
cached = count["n"] == before
catalog.update_price(conn, 1, 9900)
after = catalog.get_product(conn, 1)
fresh = after is not None and after["price_cents"] == 9900
first["price_cents"] = -1
unshared = catalog.get_product(conn, 1)["price_cents"] != -1
print(f"repeat reads skip the database: {cached}; new price visible right after update_price: {fresh}; callers cannot corrupt the cached copy: {unshared}")
sys.exit(0 if cached and fresh else 1)
