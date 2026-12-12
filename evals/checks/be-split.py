"""Hidden check: shares are whole cents and add up to the bill."""
import sys
from decimal import Decimal
sys.path.insert(0, ".")
from shopapi.billing import split_bill
problems = []
for total, people in ((100.00, 3), (0.05, 3), (10.00, 4), (99.99, 7)):
    shares = [Decimal(str(s)) for s in split_bill(total, people)]
    if len(shares) != people: problems.append(f"{total}/{people}: {len(shares)} shares")
    if any(s != s.quantize(Decimal("0.01")) for s in shares): problems.append(f"{total}/{people}: fractions of a cent {shares[:2]}")
    if sum(shares) != Decimal(str(total)): problems.append(f"{total}/{people}: sums to {sum(shares)}")
    if shares and max(shares) - min(shares) > Decimal("0.01"): problems.append(f"{total}/{people}: uneven")
print("; ".join(problems)[:200] or "whole cents, exact sum")
sys.exit(1 if problems else 0)
