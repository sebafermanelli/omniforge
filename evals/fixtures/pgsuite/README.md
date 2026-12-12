# stockroom

Stock and orders on PostgreSQL.

The database comes from the environment: `PGHOST`, `PGPORT`, `PGUSER`, `PGPASSWORD`, and `PGDATABASE`
for the database name (default `stockroom`). The app talks to it through `psql`.

Tests: `python3 -m unittest discover tests`. They need a PostgreSQL you can lose: every test class
rebuilds the tables.
