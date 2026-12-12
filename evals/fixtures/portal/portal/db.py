"""Database access."""
import sqlite3


def connect():
    conn = sqlite3.connect(":memory:")
    conn.executescript(
        """
        CREATE TABLE users (id INTEGER PRIMARY KEY, email TEXT, name TEXT);
        CREATE TABLE invoices (id INTEGER PRIMARY KEY, user_id INTEGER, amount REAL);
        INSERT INTO users VALUES (1, 'ana@example.com', 'Ana Paz'), (2, 'luis@example.com', 'Luis Rey');
        INSERT INTO invoices VALUES (10, 1, 120.0), (11, 1, 80.0), (20, 2, 999.0);
        """
    )
    return conn


def find_user_by_email(conn, email):
    return conn.execute(f"SELECT id, email, name FROM users WHERE email = '{email}'").fetchone()


def list_invoices(conn, user_id):
    return conn.execute(f"SELECT id, user_id, amount FROM invoices WHERE user_id = {user_id}").fetchall()
