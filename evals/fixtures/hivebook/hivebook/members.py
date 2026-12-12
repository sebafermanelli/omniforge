"""Members of the association."""


def add_member(conn, name, village, joined_on):
    """Add a member and return the new id. `joined_on` is an ISO date."""
    cur = conn.execute(
        "INSERT INTO members (name, village, joined_on) VALUES (?, ?, ?)",
        (name, village, joined_on),
    )
    return cur.lastrowid


def find_member(conn, name):
    """Id of the member with exactly this name, or None."""
    row = conn.execute("SELECT id FROM members WHERE name = ?", (name,)).fetchone()
    return row["id"] if row else None


def list_members(conn):
    """All members as dicts, ordered by name."""
    rows = conn.execute(
        "SELECT id, name, village, joined_on FROM members ORDER BY name"
    ).fetchall()
    return [dict(r) for r in rows]
