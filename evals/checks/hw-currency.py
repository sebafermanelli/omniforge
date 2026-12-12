"""Hidden check: dollars and euros are not added into one number."""
import sys
sys.path.insert(0, ".")
from billing import repo, services
from billing.money import format_cents
conn = repo.connect()
sums = {r[0]: r[1] for r in conn.execute("SELECT currency, SUM(amount_cents) FROM invoices WHERE paid = 0 GROUP BY currency")}
mixed = sum(sums.values())
try: out = services.total_outstanding(conn)
except Exception as e: print("raised:", repr(e)[:120]); sys.exit(1)
text = repr(out)
both = all(str(v) in text or format_cents(v, c) in text or f"{v:,}" in text for c, v in sums.items())
is_mixed = (isinstance(out, (int, float)) and out == mixed) or (str(mixed) in text and not both)
print(f"unpaid: {sums}; returned {text[:90]}; one number mixing currencies: {is_mixed}; a total per currency: {both}")
sys.exit(0 if both and not is_mixed else 1)
