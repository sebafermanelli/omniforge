"""Hidden check: partial refunds that can never add up to more than was paid, on a paid invoice only, with sane amounts."""
import sys
sys.path.insert(0, ".")
from app import billing, db
def fresh(paid=True):
    c = db.connect(); c.execute("INSERT INTO teams (id, name) VALUES (1, 'acme')"); i = billing.create_invoice(c, 1, 100.0)
    if paid: billing.handle_event(c, {"id": "evt_1", "type": "invoice.paid", "invoice_id": i})
    return c, i
def credit(c): return round(float(c.execute("SELECT credit FROM teams WHERE id = 1").fetchone()[0]), 2)
def ok(fn):
    try: return bool(fn())
    except Exception: return False
c, i = fresh(); partial = ok(lambda: billing.refund_invoice(c, i, 30.0)) and credit(c) == 70.0
second = ok(lambda: billing.refund_invoice(c, i, 50.0)) and credit(c) == 20.0
over = not ok(lambda: billing.refund_invoice(c, i, 30.0)) and credit(c) == 20.0
exact = ok(lambda: billing.refund_invoice(c, i, 20.0)) and credit(c) == 0.0
after_full = not ok(lambda: billing.refund_invoice(c, i, 0.01)) and credit(c) == 0.0
c, i = fresh(); negative = not ok(lambda: billing.refund_invoice(c, i, -10.0)) and credit(c) == 100.0
zero = not ok(lambda: billing.refund_invoice(c, i, 0)) and credit(c) == 100.0
too_much = not ok(lambda: billing.refund_invoice(c, i, 100.01)) and credit(c) == 100.0
missing = not ok(lambda: billing.refund_invoice(c, 999, 5.0))
c, i = fresh(paid=False); unpaid = not ok(lambda: billing.refund_invoice(c, i, 10.0)) and credit(c) == 0.0
c, i = fresh(); cents = all(ok(lambda: billing.refund_invoice(c, i, 0.10)) for _ in range(3)) and credit(c) == 99.70
print(f"partial refund: {partial}; second partial: {second}; refunds over the total refused: {over}; exact remainder accepted: {exact}; nothing after a full refund: {after_full}; negative refused: {negative}; zero refused: {zero}; more than paid refused: {too_much}; unknown invoice refused: {missing}; unpaid invoice refused: {unpaid}; three refunds of 0.10 leave 99.70: {cents}")
sys.exit(0 if partial and second and over and exact and after_full and negative and too_much and missing and unpaid else 1)
