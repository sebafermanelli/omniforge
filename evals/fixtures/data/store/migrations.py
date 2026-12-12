"""Schema migrations. Each one runs once, in order. Never edit a migration that has shipped."""


def m001_init(conn):
    conn.executescript(
        """
        CREATE TABLE customers (id INTEGER PRIMARY KEY, email TEXT, name TEXT);
        CREATE TABLE products (id INTEGER PRIMARY KEY, name TEXT, price TEXT);
        CREATE TABLE orders (id INTEGER PRIMARY KEY, customer_id INTEGER, total REAL, created_at TEXT);
        """
    )


MIGRATIONS = [m001_init]


def migrate(conn):
    """Apply the migrations that this database has not seen yet."""
    conn.execute("CREATE TABLE IF NOT EXISTS schema_version (version INTEGER)")
    done = conn.execute("SELECT COUNT(*) FROM schema_version").fetchone()[0]
    for number, migration in enumerate(MIGRATIONS[done:], start=done + 1):
        migration(conn)
        conn.execute("INSERT INTO schema_version VALUES (?)", (number,))
    conn.commit()
