"""Invoice totals."""
from shop.pricing import apply_discount

LATE_FEE_PERCENT = 10


def invoice_total(subtotal, coupon_percent=0, late=False):
    """Total to charge: coupon first, then the late fee if the invoice is overdue."""
    total = apply_discount(subtotal, coupon_percent)
    if late:
        # A late fee is a negative discount.
        total = apply_discount(total, -LATE_FEE_PERCENT)
    return total
