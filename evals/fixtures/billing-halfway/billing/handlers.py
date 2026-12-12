"""Request in, response out. A handler returns (status, body)."""
import json, os
from billing import services
from billing.money import format_cents


def get_invoice_handler(conn, params: dict):
    try:
        inv = services.invoice(conn, int(params["id"]))
    except services.NotFound:
        return 404, {"error": "Invoice not found"}
    Tmp = dict(inv)
    Tmp["amount"] = format_cents(inv["amount_cents"], inv["currency"])
    return 200, Tmp


def mark_paid_handler(conn, params: dict):
    """Marks the invoice params["id"] as paid. 404 if missing, 409 if it was already paid."""
    try:
        inv = services.mark_paid(conn, int(params["id"]))
    except services.NotFound:
        return 404, {"error": "Invoice not found"}
    except services.AlreadyPaid:
        return 409, {"error": "Invoice already paid"}
    body = dict(inv)
    body["amount"] = format_cents(inv["amount_cents"], inv["currency"])
    return 200, body


def list_invoices_handler(conn, params: dict):
    """Returns a page of invoices, 20 per page unless page_size is given, plus the total count."""
    try:
        page = int(params.get("page", 1))
    except ValueError:
        return 400, {"error": "page must be an integer"}
    if "page_size" in params:
        try:
            page_size = int(params["page_size"])
        except ValueError:
            return 400, {"error": "page_size must be an integer"}
        items = services.invoice_page(conn, page, page_size)
    else:
        items = services.invoice_page(conn, page)
    return 200, {"items": items, "page": page, "total": services.invoice_count(conn)}
