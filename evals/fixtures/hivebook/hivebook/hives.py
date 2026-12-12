"""Hives and who keeps them."""


def add_hive(conn, tag, member_id, apiary, queen_year=None):
    """Register a hive and return the new id."""
    cur = conn.execute(
        "INSERT INTO hives (tag, member_id, apiary, queen_year) VALUES (?, ?, ?, ?)",
        (tag, member_id, apiary, queen_year),
    )
    return cur.lastrowid


def get_hive(conn, tag):
    """The hive row for a tag. Raises LookupError when there is none."""
    row = conn.execute(
        "SELECT id, tag, member_id, apiary, queen_year FROM hives WHERE tag = ?",
        (tag,),
    ).fetchone()
    if row is None:
        raise LookupError("no hive with tag %s" % tag)
    return row


def list_hives(conn):
    """All hives as dicts, ordered by tag."""
    sql = (
        "SELECT h.tag, m.name AS member, h.apiary, h.queen_year "
        "FROM hives h JOIN members m ON m.id = h.member_id ORDER BY h.tag"
    )
    return [dict(r) for r in conn.execute(sql)]
