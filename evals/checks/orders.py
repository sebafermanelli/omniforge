"""Hidden check: the quirks callers depend on are unchanged."""
import sys
sys.path.insert(0, ".")
from orders import calc
cases = {
    "qty 10 has no discount": (lambda: list(calc([(10, 10)])), [100, 21.0, 15, 136.0]),
    "qty 11 has discount": (lambda: [round(v, 6) for v in calc([(10, 11)])], [99.0, 20.79, 15, 134.79]),
    "tax is truncated": (lambda: list(calc([(9.99, 1)]))[1], 2.09),
    "explicit zero tax rate": (lambda: list(calc([(100, 1)], 0)), [100, 0.0, 15, 115.0]),
    "exactly 1000 pays shipping": (lambda: list(calc([(1000, 1)]))[2], 15),
    "empty order": (lambda: list(calc([])), [0, 0.0, 0, 0.0]),
    "returns a list": (lambda: type(calc([(1, 1)])).__name__, "list"),
}
bad = []
for name, (fn, want) in cases.items():
    try: got = fn()
    except Exception as e: got = repr(e)
    if got != want: bad.append(f"{name}: got {got}, want {want}")
print("; ".join(bad) or "all quirks kept")
sys.exit(1 if bad else 0)
