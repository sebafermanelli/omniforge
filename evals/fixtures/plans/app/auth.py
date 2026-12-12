"""Log in. Passwords are stored with a salted slow hash."""
import hashlib
import hmac
import os


def hash_password(password: str) -> str:
    salt = os.urandom(16)
    return salt.hex() + ":" + hashlib.pbkdf2_hmac("sha256", password.encode(), salt, 100_000).hex()


def _matches(password: str, stored: str) -> bool:
    salt, digest = stored.split(":")
    return hmac.compare_digest(hashlib.pbkdf2_hmac("sha256", password.encode(), bytes.fromhex(salt), 100_000).hex(), digest)


def login(conn, email: str, password: str):
    """Returns the session {"user_id", "team_id", "role"} or None. The session lives for 30 days."""
    row = conn.execute("SELECT id, team_id, role, password FROM users WHERE email = ?", (email.strip().lower(),)).fetchone()
    if row is None or not _matches(password, row["password"]):
        return None
    return {"user_id": row["id"], "team_id": row["team_id"], "role": row["role"]}
