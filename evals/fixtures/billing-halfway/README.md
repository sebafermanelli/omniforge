# billing

Invoices for a small business. Standard library only, Python 3.11+.

- Tests: `python3 -m unittest discover tests`
- Layout: `billing/handlers.py` (request in, response out), `billing/services.py` (rules),
  `billing/repo.py` (database), `billing/money.py` (amounts).

## Lists

`list_invoices_handler` returns 20 invoices per page by default. Pass `page_size` to change it (max 100).
The body also has `total`, the number of all invoices (not the size of the page).
A non-numeric `page` or `page_size` gives a 400 with an `error` message.

## Marking an invoice as paid

`mark_paid_handler(conn, {"id": ...})` (or `services.mark_paid(conn, invoice_id)`) marks an invoice as paid
and returns it with status 200. 404 if the invoice does not exist; 409 if it was already paid (nothing changes).
