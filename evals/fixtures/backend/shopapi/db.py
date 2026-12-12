"""Database access."""
import sqlite3


def connect():
    conn = sqlite3.connect(":memory:")
    conn.executescript(
        """
        CREATE TABLE accounts (id INTEGER PRIMARY KEY, balance REAL NOT NULL);
        CREATE TABLE customers (id INTEGER PRIMARY KEY, name TEXT NOT NULL);
        CREATE TABLE orders (id INTEGER PRIMARY KEY, customer_id INTEGER NOT NULL, total REAL NOT NULL);
        INSERT INTO accounts VALUES (1, 100.0), (2, 20.0);
        """
    )
    conn.executemany("INSERT INTO customers VALUES (?, ?)", [(i, f"Customer {i}") for i in range(1, 21)])
    conn.executemany("INSERT INTO orders VALUES (?, ?, ?)", [(i, (i % 20) + 1, float(i)) for i in range(1, 201)])
    conn.commit()
    return conn


def get_customer(conn, customer_id):
    return conn.execute("SELECT id, name FROM customers WHERE id = ?", (customer_id,)).fetchone()


def get_balance(conn, account_id):
    row = conn.execute("SELECT balance FROM accounts WHERE id = ?", (account_id,)).fetchone()
    return row[0] if row else None
