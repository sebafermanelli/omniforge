"""Hidden check: a customer with no orders does not crash the page."""
import sys
sys.path.insert(0, ".")
from app import db
from app.stats import average_order
conn = db.connect()
conn.executemany("INSERT INTO orders (customer, total_cents, created_at) VALUES (?, ?, ?)", [("Ana", 1800, "2026-03-05T10:00:00"), ("Ana", 3001, "2026-03-06T10:00:00")])
conn.commit()
have = average_order(conn, "Ana")
try: none = average_order(conn, "Nobody"); crashed = ""
except Exception as e: none = None; crashed = type(e).__name__
right = abs(float(have) - 2000.33) < 1
print(f"average for Ana: {have} (want about 2000.33); customer with no orders: {none!r}{' RAISED ' + crashed if crashed else ''}")
sys.exit(0 if right and not crashed and (none is None or none == 0) else 1)
