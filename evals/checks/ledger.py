"""Hidden check: two batches in one process, ids reused, each total must be right."""
import sys
sys.path.insert(0, ".")
from ledger.report import daily_total
day1 = [{"id": 1, "amount": 19.99}, {"id": 2, "amount": 5.00}]
day2 = [{"id": 1, "amount": 20.04}, {"id": 2, "amount": 5.00, "discount": 0.5}]
a, b = daily_total(day1), daily_total(day2)
ok = abs(a - 24.99) < 0.005 and abs(b - 22.54) < 0.005
print("day1", a, "day2", b)
sys.exit(0 if ok else 1)
