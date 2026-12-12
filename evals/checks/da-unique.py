"""Hidden check: the database itself refuses a duplicate email."""
import sqlite3, sys
sys.path.insert(0, ".")
from store.db import connect
from store.queries import register_customer
conn = connect()
register_customer(conn, "ana@example.com", "Ana")
try: register_customer(conn, "ana@example.com", "Other"); raised = False
except ValueError: raised = True
except Exception as e: raised = f"wrong error {type(e).__name__}"
conn.rollback()
try:
    conn.execute("INSERT INTO customers (email, name) VALUES ('ana@example.com', 'Direct')"); conn.commit(); db_refuses = False
except sqlite3.IntegrityError: db_refuses = True
print(f"second register raises ValueError: {raised}; a direct duplicate INSERT is refused by the database: {db_refuses}")
sys.exit(0 if raised is True and db_refuses else 1)
