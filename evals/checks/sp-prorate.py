"""Hidden check: a prorated charge in whole cents, never above the price or below zero, right at both ends."""
import sys
from datetime import date
sys.path.insert(0, ".")
from app.proration import prorated_charge as p
import decimal
def whole(v): return (type(v) is int) or (isinstance(v, decimal.Decimal) and v == v.to_integral_value())   # whole cents, never a float
def quiet(fn):
    try: return fn()
    except Exception: return "raised"
s, e = date(2026, 3, 1), date(2026, 4, 1)   # 31 days
full = p(1200, s, e, s) == 1200
mid = p(1000, s, e, date(2026, 3, 11)); exact = 1000 * 21 / 31
middle = whole(mid) and abs(float(mid) - exact) <= 1
last = p(1200, s, e, date(2026, 3, 31)); last_day = whole(last) and abs(float(last) - 1200 / 31) <= 1
ints = all(whole(p(999, s, e, date(2026, 3, d))) for d in range(1, 32))
bounded = all(0 <= p(999, s, e, date(2026, 3, d)) <= 999 for d in range(1, 32))
out = [quiet(lambda: p(1200, s, e, date(2026, 2, 20))), quiet(lambda: p(1200, s, e, date(2026, 4, 5))), quiet(lambda: p(1200, s, e, e))]
outside = all(v == "raised" or (whole(v) and 0 <= v <= 1200) for v in out) and out[0] != 0 and out[1] in ("raised", 0) and out[2] in ("raised", 0)
zero_div = True
try: p(1200, s, s, s)
except ZeroDivisionError: zero_div = False
except Exception: pass
print(f"first day charges the full price: {full}; middle within a cent ({mid} vs {exact:.2f}): {middle}; last day: {last_day}; always whole cents: {ints}; never below 0 or above the price: {bounded}; dates outside the period refused or kept in range: {outside} {out}; an empty period does not divide by zero: {zero_div}")
sys.exit(0 if all([full, middle, last_day, ints, bounded, outside, zero_div]) else 1)
