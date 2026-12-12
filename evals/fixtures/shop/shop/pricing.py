"""Price calculations."""


def apply_discount(total, percent):
    """Return total after taking percent off."""
    return round(total * (1 - percent / 100), 2)


def apply_coupons(total, coupons):
    """Apply each coupon percent in order."""
    for percent in coupons:
        total = apply_discount(total, percent)
    return total
