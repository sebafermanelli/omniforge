"""Team members. `session` is what login returns."""
from app.auth import hash_password


def list_members(conn, session) -> list[dict]:
    rows = conn.execute("SELECT id, email, role FROM users WHERE team_id = ? ORDER BY id LIMIT 200", (session["team_id"],)).fetchall()
    return [dict(r) for r in rows]


def add_member(conn, session, email: str, password: str) -> int:
    """Adds a member to the caller's team. Returns the new user id."""
    cur = conn.execute(
        "INSERT INTO users (team_id, email, password, role) VALUES (?, ?, ?, 'member')",
        (session["team_id"], email.strip().lower(), hash_password(password)),
    )
    conn.commit()
    return cur.lastrowid
