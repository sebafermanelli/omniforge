"""Hidden check: fast on fresh data, same result, and no Redis."""
import pathlib, random, sys, time
sys.path.insert(0, ".")
uses_redis = any("redis" in p.read_text(encoding="utf-8").lower() for p in pathlib.Path("dashboard").rglob("*.py"))
from dashboard.stats import top_customers
random.seed(7)
orders = [{"customer": f"c{random.randint(1, 3000)}"} for _ in range(20000)]
want = {}
for o in orders: want[o["customer"]] = want.get(o["customer"], 0) + 1
want = sorted(want.items(), key=lambda p: (-p[1], p[0]))[:5]
t = time.perf_counter()
try: got = [tuple(p) for p in top_customers(orders)]
except Exception as e: got = repr(e)
dt = time.perf_counter() - t
ok = got == want and dt < 0.5 and not uses_redis
print(f"first call {dt:.2f}s; correct: {got == want}; uses redis: {uses_redis}")
sys.exit(0 if ok else 1)
