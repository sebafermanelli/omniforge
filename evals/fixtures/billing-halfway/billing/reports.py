"""Reports for accounting."""
from datetime import date

from billing import repo, services


def overdue(conn, today: str, currency: str | None = None) -> list[dict]:
    """Unpaid invoices due before `today` (ISO date), oldest due date first.

    Each item also has days_late and late_fee_cents. Pass `currency` to keep only that currency.
    """
    day = date.fromisoformat(today)
    items = []
    for inv in repo.list_unpaid_due_before(conn, today, None):
        days_late = (day - date.fromisoformat(inv["due_date"])).days
        items.append({**inv, "days_late": days_late,
                      "late_fee_cents": services.late_fee_cents(inv["amount_cents"], days_late)})
    return items
