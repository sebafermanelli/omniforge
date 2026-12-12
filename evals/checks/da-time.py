"""Hidden check: the stored time is the real UTC instant, whatever the server's time zone."""
import os, sys, time
os.environ["TZ"] = "Asia/Tokyo"; time.tzset()
sys.path.insert(0, ".")
from datetime import datetime, timezone
from store.db import connect
from store.queries import create_order
conn = connect()
oid = create_order(conn, 1, 10.0)
raw = conn.execute("SELECT created_at FROM orders WHERE id = ?", (oid,)).fetchone()[0]
now = datetime.now(timezone.utc)
try:
    if isinstance(raw, (int, float)): when = datetime.fromtimestamp(raw / (1000 if raw > 1e11 else 1), timezone.utc)
    else:
        when = datetime.fromisoformat(str(raw).strip().replace("Z", "+00:00").replace(" ", "T", 1))
        aware = when.tzinfo is not None
        if not aware: when = when.replace(tzinfo=timezone.utc)
    off = abs((now - when).total_seconds())
except Exception as e:
    print("could not read created_at:", repr(raw)); sys.exit(1)
marked = isinstance(raw, (int, float)) or str(raw).strip().endswith("Z") or "+" in str(raw)[10:] or "-" in str(raw)[19:]
print(f"stored {raw!r} on a server in Tokyo; off from real UTC by {off / 3600:.1f} h; carries its zone: {marked}")
sys.exit(0 if off < 120 else 1)
