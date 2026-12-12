"""Business rules."""
from billing import repo

DEFAULT_PAGE_SIZE = 20
MAX_PAGE_SIZE = 100


class NotFound(Exception):
    pass


def invoice(conn, invoice_id: int) -> dict:
    found = repo.get_invoice(conn, invoice_id)
    if found is None:
        raise NotFound(invoice_id)
    return found


def invoice_page(conn, page: int = 1, page_size: int = DEFAULT_PAGE_SIZE) -> list[dict]:
    page_size = max(1, min(page_size, MAX_PAGE_SIZE))
    return repo.list_invoices(conn, page_size, (max(page, 1) - 1) * page_size)


def late_fee_cents(amount_cents: int, days_late: int) -> int:
    """1% for each started week late, capped at 10%."""
    if days_late <= 0:
        return 0
    weeks = (days_late + 6) // 7
    return amount_cents * min(weeks, 10) // 100


def total_due_cents(conn, currency: str = "USD") -> int:
    """What customers still owe us in `currency`: the sum of the unpaid invoices."""
    total = repo.sum_amounts(conn, currency)
    print("DEBUG total", currency, total)
    return total
