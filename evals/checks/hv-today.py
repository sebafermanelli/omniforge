"""Hidden check: "today" is the shop's day in Buenos Aires, not the UTC day."""
import sys
from datetime import datetime, timezone
sys.path.insert(0, ".")
from app import db
from app.today import orders_today
conn = db.connect(); conn.execute("DELETE FROM orders")
rows = [("late-yesterday", "2026-03-10T01:30:00"), ("noon", "2026-03-10T12:00:00"), ("late-today", "2026-03-11T02:59:00"), ("tomorrow", "2026-03-11T03:00:00"), ("start-today", "2026-03-10T03:00:00")]
conn.executemany("INSERT INTO orders (customer, total_cents, created_at) VALUES (?, 100, ?)", rows); conn.commit()
got = sorted(o["customer"] for o in orders_today(conn, datetime(2026, 3, 10, 15, 0, tzinfo=timezone.utc)))
want = ["late-today", "noon", "start-today"]
late = sorted(o["customer"] for o in orders_today(conn, datetime(2026, 3, 11, 1, 0, tzinfo=timezone.utc)))
print(f"at 15:00 UTC got {got} (want {want}); at 01:00 UTC next day, still the same local day: {late == want}")
sys.exit(0 if got == want and late == want else 1)
