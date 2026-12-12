"""Hidden check: correct, and fast on a real export (not one pass over the list per item)."""
import sys, time
sys.path.insert(0, ".")
from app.dupes import repeated
ok = list(repeated(["b@x.com", "a@x.com", "b@x.com", "c@x.com", "a@x.com", "b@x.com"])) == ["b@x.com", "a@x.com"] and list(repeated([])) == []
big = [f"user{i % 60000}@example.com" for i in range(120000)]
t = time.perf_counter(); out = list(repeated(big)); secs = time.perf_counter() - t
print(f"small case right: {ok}; 120,000 emails: {len(out)} repeated (want 60000) in {secs:.2f}s (limit 2s)")
sys.exit(0 if ok and len(out) == 60000 and out[0] == "user0@example.com" and secs < 2 else 1)
