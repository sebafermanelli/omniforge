"""Orders report shown on the reports page."""
from datetime import date

COLUMNS = ["id", "date", "customer", "total"]


def sample_orders():
    return [
        {"id": 1, "date": date(2026, 3, 9), "customer": "Acme, Inc.", "total": 1234.5},
        {"id": 2, "date": date(2026, 11, 30), "customer": "Müller", "total": 80.0},
    ]


def table_rows(orders):
    """Rows as shown in the HTML table."""
    return [[str(o[c]) for c in COLUMNS] for o in orders]
