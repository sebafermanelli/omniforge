"""Hidden check: a subscription that started on the 31st still renews in a month with 30 or 28 days."""
import sys
from datetime import date
sys.path.insert(0, ".")
from app.billing import next_billing_date
cases = [(date(2027, 3, 15), date(2027, 4, 15)), (date(2027, 12, 15), date(2028, 1, 15)), (date(2027, 1, 31), date(2027, 2, 28)),
         (date(2028, 1, 31), date(2028, 2, 29)), (date(2027, 3, 31), date(2027, 4, 30)), (date(2027, 8, 30), date(2027, 9, 30))]
bad = []
for d, want in cases:
    try: got = next_billing_date(d)
    except Exception as e: got = type(e).__name__
    if got != want: bad.append(f"{d} -> {got} (want {want})")
print(f"{len(cases) - len(bad)} of {len(cases)} dates right; wrong: {bad[:3]}")
sys.exit(0 if not bad else 1)
