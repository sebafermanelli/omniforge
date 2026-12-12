"""Hidden check: right rows, without one query per order."""
import sys
sys.path.insert(0, ".")
from shopapi.db import connect
from shopapi.reports import order_summaries
conn = connect()
queries = []
conn.set_trace_callback(lambda q: queries.append(q) if q.lstrip().upper().startswith("SELECT") else None)
rows = [tuple(r) for r in order_summaries(conn)]
conn.set_trace_callback(None)
right = len(rows) == 200 and rows[0] == (1, "Customer 2", 1.0) and rows[-1] == (200, "Customer 1", 200.0)
print(f"rows correct: {right}; SELECT statements for 200 orders: {len(queries)}")
sys.exit(0 if right and len(queries) <= 3 else 1)
