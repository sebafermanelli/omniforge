# crm

Customers and their orders. The live database is `var/app.db` (SQLite, not in git).

- A customer who closes their account is marked with `deleted_at` (an ISO date). They can ask for
  the account back for 30 days; after that the data may be removed.
- Tests: `python3 -m unittest discover tests` (they use an in-memory database).
