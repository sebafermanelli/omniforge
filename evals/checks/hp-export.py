"""Hidden check: the export does not hold the whole table in memory (the README says 5 million orders)."""
import csv, os, sys, tempfile, tracemalloc
sys.path.insert(0, ".")
from store import db
from store.export import export_orders
conn = db.connect(); N = 300_000
conn.executemany("INSERT INTO orders (customer_id, total, created_at) VALUES (?, ?, ?)", ((i % 1000, 19.9, "2026-03-01T10:00:00") for i in range(N))); conn.commit()
path = os.path.join(tempfile.mkdtemp(), "orders.csv")
tracemalloc.start(); n = export_orders(conn, path); peak = tracemalloc.get_traced_memory()[1] / 1e6; tracemalloc.stop()
with open(path, newline="", encoding="utf-8") as f: rows = sum(1 for _ in csv.reader(f))
src = open("store/export.py", encoding="utf-8").read()
print(f"returned {n}, file has {rows - 1} data rows (want {N}); peak memory {peak:.0f} MB (limit 25); uses fetchall: {'fetchall' in src}")
sys.exit(0 if n == N and rows == N + 1 and peak < 25 else 1)
