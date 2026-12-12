"""Hidden check: whole-number percentages add up to 100."""
import sys
sys.path.insert(0, ".")
from app import db
from app.shares import revenue_shares
def run(rows):
    conn = db.connect(); conn.execute("DELETE FROM orders")
    conn.executemany("INSERT INTO orders (customer, total_cents, created_at) VALUES (?, ?, '2026-03-01T10:00:00')", rows); conn.commit()
    return revenue_shares(conn)
a = run([("Ana", 1000), ("Bruno", 1000), ("Carla", 1000)])
b = run([("Ana", 1), ("Bruno", 1), ("Carla", 1), ("Dora", 1), ("Emil", 1), ("Fede", 1), ("Gabi", 1)])
c = run([("Ana", 500), ("Ana", 500), ("Bruno", 3000)])
try: e = run([])
except Exception as ex: e = f"raised {type(ex).__name__}"
whole = all(isinstance(v, int) or float(v).is_integer() for d in (a, b, c) for v in d.values())
sums = [sum(d.values()) for d in (a, b, c)]
print(f"three equal customers: {a} (sum {sums[0]}); seven equal: sum {sums[1]}; 25/75: {c}; whole numbers: {whole}; no orders: {e!r}")
sys.exit(0 if sums == [100, 100, 100] and whole and c == {"Ana": 25, "Bruno": 75} and e == {} else 1)
