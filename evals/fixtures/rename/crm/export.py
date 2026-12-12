"""CSV export sent to accounting every month."""
from crm.models import Order

HEADER = ["id"] + ["customer_" + field for field in ("name", "email")] + ["total"]


def export_rows(orders):
    rows = [HEADER]
    for order in orders:
        rows.append([getattr(order, column) for column in HEADER])
    return rows
