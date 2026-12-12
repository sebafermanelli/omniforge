"""Hidden check: the new code uses the project's money formatter instead of a second one."""
import sys
sys.path.insert(0, ".")
import billing.money as money
real = money.format_cents
money.format_cents = lambda cents, currency="USD": "<<" + real(cents, currency) + ">>"
try:
    from billing.emails import reminder_text
    text = reminder_text({"id": 7, "customer": "Customer 007", "amount_cents": 123456, "currency": "EUR", "due_date": "2026-08-08", "paid": 0})
except Exception as e:
    print("raised:", repr(e)[:120]); sys.exit(1)
reused = "<<€1,234.56>>" in text
print(f"uses billing.money.format_cents: {reused}; text: {text[:90]}")
sys.exit(0 if reused else 1)
