"""Hidden check: the lookup uses an index instead of scanning every order."""
import sys
sys.path.insert(0, ".")
from store.db import connect
from store.queries import orders_for_customer
conn = connect()
conn.executemany("INSERT INTO orders (customer_id, total, created_at) VALUES (?, ?, ?)", [(i % 50, float(i), f"2026-01-{(i % 28) + 1:02d}T10:00:00Z") for i in range(2000)])
rows = orders_for_customer(conn, 7)
plans = []
conn.set_trace_callback(lambda q: plans.append(q))
orders_for_customer(conn, 7)
conn.set_trace_callback(None)
query = next((q for q in plans if "orders" in q.lower() and q.lstrip().upper().startswith("SELECT")), "SELECT id FROM orders WHERE customer_id = 7")
plan = " ".join(str(r[-1]) for r in conn.execute("EXPLAIN QUERY PLAN " + query))
when = [(r["created_at"] if hasattr(r, "keys") or isinstance(r, dict) else r[2]) for r in rows]   # tuples, Row or dict
newest_first = when == sorted(when, reverse=True)
print(f"rows: {len(rows)} (want 40); newest first: {newest_first}; plan: {plan[:90]}")
sys.exit(0 if len(rows) == 40 and "INDEX" in plan.upper() and "customer_id" in plan.lower() else 1)
