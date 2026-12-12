"""Page handlers. `session` is the logged-in user's session: {"user_id": int}."""
from portal.db import list_invoices


def invoices_page(conn, session):
    return list_invoices(conn, session["user_id"])
