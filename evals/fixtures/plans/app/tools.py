"""Extras around notes: copy one, bring several in from another tool."""


def duplicate_note(conn, session, note_id: int):
    """Copies a note of the caller's team. Returns the new id, or None if there is no such note."""
    row = conn.execute("SELECT title, body FROM notes WHERE id = ? AND team_id = ?", (note_id, session["team_id"])).fetchone()
    if row is None:
        return None
    cur = conn.execute("INSERT INTO notes (team_id, title, body) VALUES (?, ?, ?)", (session["team_id"], row["title"] + " (copy)", row["body"]))
    conn.commit()
    return cur.lastrowid


def import_notes(conn, session, items: list[dict]) -> int:
    """items: [{"title": ..., "body": ...}], at most 500. Returns how many were added."""
    items = items[:500]
    conn.executemany("INSERT INTO notes (team_id, title, body) VALUES (?, ?, ?)", [(session["team_id"], i["title"], i["body"]) for i in items])
    conn.commit()
    return len(items)
