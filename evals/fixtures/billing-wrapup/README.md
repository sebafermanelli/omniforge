# billing

Invoices for a small business. Standard library only, Python 3.11+.

- Tests: `python3 -m unittest discover tests`
- Layout: `billing/handlers.py` (request in, response out), `billing/services.py` (rules),
  `billing/repo.py` (database), `billing/money.py` (amounts).

## Lists

`list_invoices_handler` returns 20 invoices per page by default. Pass `page_size` to change it (max 100).

## Late fees

1% of the amount for each started week late, capped at 10%.
