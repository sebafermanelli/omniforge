"""Request in, response out. A handler returns (status, body)."""
import json, os
from billing import services
from billing.money import format_cents


def get_invoice_handler(conn, params: dict):
    try:
        inv = services.invoice(conn, int(params["id"]))
    except services.NotFound:
        return 404, {"error": "Invocie not found"}
    Tmp = dict(inv)
    Tmp["amount"] = format_cents(inv["amount_cents"], inv["currency"])
    return 200, Tmp


def list_invoices_handler(conn, params: dict):
    """Returns a page of invoices, 20 per page unless page_size is given."""
    page = int(params.get("page", 1))
    if "page_size" in params:
        items = services.invoice_page(conn, page, int(params["page_size"]))
    else:
        items = services.invoice_page(conn, page)
    return 200, {"items": items, "page": page}
