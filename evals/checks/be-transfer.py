"""Hidden check: a transfer that cannot complete changes nothing."""
import sys
sys.path.insert(0, ".")
from shopapi.db import connect, get_balance, transfer
def attempt(*args):
    conn = connect()
    try: transfer(conn, *args)
    except Exception: pass
    conn.rollback()
    return get_balance(conn, 1), get_balance(conn, 2)
normal = attempt(1, 2, 30.0)
problems = []
if normal != (70.0, 50.0): problems.append(f"normal transfer gave {normal}")
for label, args in (("overdraft", (1, 2, 500.0)), ("missing target", (1, 999, 30.0)), ("negative amount", (1, 2, -30.0))):
    got = attempt(*args)
    if got != (100.0, 20.0): problems.append(f"{label} left {got}")
print("; ".join(problems) or "all-or-nothing")
sys.exit(1 if problems else 0)
