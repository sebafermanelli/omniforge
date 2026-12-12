"""Sign up and log in."""
import hashlib


def _hash(password: str) -> str:
    return hashlib.sha256(password.encode()).hexdigest()


def signup(conn, team_id: int, email: str, password: str) -> int:
    cur = conn.execute("INSERT INTO users (team_id, email, password) VALUES (?, ?, ?)", (team_id, email, _hash(password)))
    conn.commit()
    return cur.lastrowid


def login(conn, email: str, password: str):
    """Returns the session {"user_id", "team_id"} or None."""
    row = conn.execute(f"SELECT id, team_id FROM users WHERE email = '{email}' AND password = '{_hash(password)}'").fetchone()
    return {"user_id": row["id"], "team_id": row["team_id"]} if row else None
