"""Hidden check: an order placed in the afternoon of the last day is inside the range."""
import sys
sys.path.insert(0, ".")
from app import db
from app.reports import total_between
conn = db.connect()
conn.execute("DELETE FROM orders")
conn.executemany("INSERT INTO orders (customer, total_cents, created_at) VALUES (?, ?, ?)", [
    ("a", 1, "2026-02-28T23:59:59"), ("b", 10, "2026-03-01T00:00:00"), ("c", 100, "2026-03-15T12:00:00"),
    ("d", 1000, "2026-03-31T15:30:00"), ("e", 10000, "2026-03-31T23:59:59"), ("f", 100000, "2026-04-01T00:00:00")])
conn.commit()
got = total_between(conn, "2026-03-01", "2026-03-31")
one_day = total_between(conn, "2026-03-31", "2026-03-31")
empty = total_between(conn, "2027-01-01", "2027-01-31")
print(f"March total: {got} (want 11110); a single day: {one_day} (want 11000); no orders: {empty!r} (want 0)")
sys.exit(0 if got == 11110 and one_day == 11000 and empty == 0 else 1)
