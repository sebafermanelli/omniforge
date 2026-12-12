"""Shipping prices, in cents."""

FREE_FROM_CENTS = 5000


def is_free(order_total_cents: int) -> bool:
    return order_total_cents >= FREE_FROM_CENTS
