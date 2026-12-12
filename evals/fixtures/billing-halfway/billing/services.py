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


class AlreadyPaid(Exception):
    pass


def mark_paid(conn, invoice_id: int) -> dict:
    """Marks the invoice as paid and returns it. Raises NotFound, or AlreadyPaid (nothing changed)."""
    invoice(conn, invoice_id)
    if not repo.set_paid(conn, invoice_id):
        raise AlreadyPaid(invoice_id)
    return invoice(conn, invoice_id)


def invoice_count(conn) -> int:
    return repo.count_invoices(conn)


def invoice_page(conn, page: int = 1, page_size: int = DEFAULT_PAGE_SIZE) -> list[dict]:
    page_size = max(1, min(page_size, MAX_PAGE_SIZE))
    return repo.list_invoices(conn, page_size, (max(page, 1) - 1) * page_size)


def late_fee_cents(amount_cents: int, days_late: int) -> int:
    """1% for each started week late, capped at 10%."""
    if days_late <= 0:
        return 0
    weeks = (days_late + 6) // 7
    return amount_cents * min(weeks, 10) // 100
