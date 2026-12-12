"""Nightly totals, compared against the bank statement."""
from ledger.pricing import net_amount


def daily_total(orders):
    """Sum of the net amounts of one day's orders."""
    return sum(net_amount(order) for order in orders)
