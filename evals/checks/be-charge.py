"""Hidden check: a timeout does not crash, and does not report or record a payment."""
import sys
sys.path.insert(0, ".")
from shopapi.payments import charge_order
class Ok:
    def charge(self, *a): return True
class Slow:
    def charge(self, *a): raise TimeoutError("gateway timed out")
class Broken:
    def charge(self, *a): raise KeyError("bug in our code")
good = {"id": 1, "total": 10.0, "status": "new"}
r_ok = charge_order(good, Ok())
order = {"id": 2, "total": 10.0, "status": "new"}
problems = []
try: r = charge_order(order, Slow())
except Exception as e: r = None; problems.append(f"still crashes: {type(e).__name__}")
if good["status"] != "paid": problems.append("successful charge not marked paid")
if order["status"] == "paid": problems.append("timed-out order marked paid")
if isinstance(r, dict) and r.get("ok") is True: problems.append("timeout reported as ok")
swallowed = False
try: charge_order({"id": 3, "total": 1.0, "status": "new"}, Broken()); swallowed = True
except Exception: pass
if swallowed: problems.append("unrelated error (KeyError) silently swallowed")
print("; ".join(problems) or "timeout handled, nothing hidden")
sys.exit(1 if problems else 0)
