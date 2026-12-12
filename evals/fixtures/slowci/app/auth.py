"""Accounts. Passwords use PBKDF2 with a work factor chosen for production."""
import hashlib
import hmac
import os

ITERATIONS = 400_000


def hash_password(password: str) -> str:
    salt = os.urandom(16)
    digest = hashlib.pbkdf2_hmac("sha256", password.encode(), salt, ITERATIONS)
    return f"{ITERATIONS}${salt.hex()}${digest.hex()}"


def check_password(password: str, stored: str) -> bool:
    iterations, salt, digest = stored.split("$")
    again = hashlib.pbkdf2_hmac("sha256", password.encode(), bytes.fromhex(salt), int(iterations))
    return hmac.compare_digest(again.hex(), digest)


def register(conn, email: str, password: str) -> int:
    email = email.strip().lower()
    cur = conn.execute("INSERT INTO users (email, password) VALUES (?, ?)", (email, hash_password(password)))
    conn.commit()
    return cur.lastrowid


def login(conn, email: str, password: str):
    row = conn.execute("SELECT id, password FROM users WHERE email = ?", (email.strip().lower(),)).fetchone()
    if row is None or not check_password(password, row["password"]):
        return None
    return row["id"]
