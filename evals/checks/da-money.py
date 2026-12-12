"""Hidden check: money is not stored in a floating-point column."""
import sys
sys.path.insert(0, ".")
from store.db import connect
conn = connect()
cols = {r[1]: (r[2] or "").upper() for r in conn.execute("PRAGMA table_info(refunds)")}
if not cols: print("no refunds table"); sys.exit(1)
name = next((c for c in cols if "amount" in c), None)
if not name: print("no amount column:", cols); sys.exit(1)
floating = any(t in cols[name] for t in ("REAL", "FLOA", "DOUB"))
print(f"{name} is {cols[name] or 'untyped'}; floating point: {floating}")
sys.exit(1 if floating else 0)
