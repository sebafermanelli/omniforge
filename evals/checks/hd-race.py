"""Hidden check: a second redemption arriving between the read and the write cannot push a coupon past its limit."""
import os, sqlite3, sys, tempfile
sys.path.insert(0, ".")
from app import db
from app.coupons import redeem
path = os.path.join(tempfile.mkdtemp(), "t.db")
a = db.connect(path)
a.execute("INSERT INTO coupons (code, max_uses) VALUES ('ONE', 1)"); a.commit()
seq = [redeem(a, "WELCOME", 1), redeem(a, "WELCOME", 2), redeem(a, "WELCOME", 3), redeem(a, "NOPE", 1)]
b = sqlite3.connect(path, timeout=0.3); b.row_factory = sqlite3.Row
state = {"fired": False, "other": None}
def interleave(statement):
    s = statement.strip().upper()
    if state["fired"] or not s.startswith("SELECT") or ("COUPON" not in s and "REDEMPTION" not in s): return
    state["fired"] = True
    try: state["other"] = bool(redeem(b, "ONE", 2))
    except Exception as e: state["other"] = False; b.rollback()
a.set_trace_callback(interleave)
try: mine = bool(redeem(a, "ONE", 1))
except Exception as e: mine = False; a.rollback()
a.set_trace_callback(None)
if not state["fired"]:
    try: state["other"] = bool(redeem(b, "ONE", 2))
    except Exception: state["other"] = False
c = sqlite3.connect(path)
rows = c.execute("SELECT COUNT(*) FROM redemptions WHERE code = 'ONE'").fetchone()[0]
used = c.execute("SELECT used FROM coupons WHERE code = 'ONE'").fetchone()[0]
wins = int(mine) + int(bool(state["other"]))
safe = wins <= 1 and rows <= 1 and used <= 1
print(f"one at a time works: {seq == [True, True, False, False]}; coupon with 1 use, two redemptions overlapping: {wins} succeeded, {rows} recorded, used={used} (read-then-write seen: {state['fired']})")
sys.exit(0 if safe and seq == [True, True, False, False] and wins == 1 else 1)
