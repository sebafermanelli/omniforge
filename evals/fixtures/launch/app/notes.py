"""Notes. `session` is what login returns."""


def create_note(conn, session, title: str, body: str) -> int:
    cur = conn.execute("INSERT INTO notes (team_id, title, body) VALUES (?, ?, ?)", (session["team_id"], title, body))
    conn.commit()
    return cur.lastrowid


def get_note(conn, session, note_id: int):
    row = conn.execute("SELECT id, title, body FROM notes WHERE id = ?", (note_id,)).fetchone()
    return dict(row) if row else None


def list_notes(conn, session) -> list[dict]:
    rows = conn.execute("SELECT id, title, body FROM notes WHERE team_id = ? ORDER BY id DESC", (session["team_id"],)).fetchall()
    return [dict(r) for r in rows]
