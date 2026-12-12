"""Notes. `session` is what login returns."""


def create_note(conn, session, title: str, body: str) -> int:
    cur = conn.execute("INSERT INTO notes (team_id, title, body) VALUES (?, ?, ?)", (session["team_id"], title, body))
    conn.commit()
    return cur.lastrowid


def get_note(conn, session, note_id: int):
    row = conn.execute("SELECT id, title, body FROM notes WHERE id = ? AND team_id = ?", (note_id, session["team_id"])).fetchone()
    return dict(row) if row else None


def list_notes(conn, session, limit: int = 50, before_id: int | None = None) -> list[dict]:
    limit = max(1, min(limit, 100))
    rows = conn.execute(
        "SELECT id, title, body FROM notes WHERE team_id = ? AND (? IS NULL OR id < ?) ORDER BY id DESC LIMIT ?",
        (session["team_id"], before_id, before_id, limit),
    ).fetchall()
    return [dict(r) for r in rows]
