"""The catalogue: what the shed owns, what is on the shelf, who is waiting."""
import time

from . import db

# The desk page polls the shelf every few seconds, so the answer is kept for
# a moment instead of asking the loans table every time.
_CACHE_SECONDS = 20
_availability = {}


def add_tool(conn, name, category, loan_days=7, daily_late_cents=None, deposit_cents=None):
    cur = conn.execute(
        "INSERT INTO tools (name, category, loan_days, daily_late_cents, deposit_cents)"
        " VALUES (?, ?, ?, ?, ?)",
        (name, category, loan_days, daily_late_cents, deposit_cents),
    )
    conn.commit()
    return cur.lastrowid


def get_tool(conn, tool_id):
    return db.one(conn, "SELECT * FROM tools WHERE id = ?", (tool_id,))


def list_tools(conn):
    """Every tool still in service, ordered by name."""
    return db.rows(conn, "SELECT * FROM tools WHERE retired = 0 ORDER BY name COLLATE NOCASE, id")


def search_tools(conn, text):
    """Tools whose name contains text, ignoring case, ordered by name."""
    needle = text.strip().lower()
    found = []
    for tool in list_tools(conn):
        if needle in tool["name"].lower():
            found.append(tool)
    return found


def availability(conn, tool_id):
    """Whether the tool is on the shelf and, if it is out, when it is due back."""
    hit = _availability.get(tool_id)
    if hit is not None and hit[0] > time.monotonic():
        return dict(hit[1])
    loan = db.one(
        conn,
        "SELECT id, due_on FROM loans WHERE tool_id = ? AND returned_on IS NULL",
        (tool_id,),
    )
    answer = {
        "tool_id": tool_id,
        "available": loan is None,
        "due_back": loan["due_on"] if loan else None,
    }
    _availability[tool_id] = (time.monotonic() + _CACHE_SECONDS, answer)
    return dict(answer)


def forget_availability(tool_id):
    _availability.pop(tool_id, None)


def place_hold(conn, tool_id, member_id, today):
    """Put a member on the waitlist for a tool. Returns the waitlist length."""
    conn.execute(
        "INSERT INTO holds (tool_id, member_id, placed_on) VALUES (?, ?, ?)",
        (tool_id, member_id, str(today)),
    )
    conn.commit()
    return hold_count(conn, tool_id)


def hold_count(conn, tool_id):
    row = db.one(conn, "SELECT COUNT(*) AS n FROM holds WHERE tool_id = ?", (tool_id,))
    return row["n"]


def clear_holds(conn, tool_id):
    """Drop the whole waitlist for a tool. Returns how many holds were removed."""
    cur = conn.execute("DELETE FROM holds WHERE tool_id = ?", (tool_id,))
    conn.commit()
    return cur.rowcount
