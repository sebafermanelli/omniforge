"""Hive inspections: brood, mites and beetles found on each visit."""
from .hives import get_hive

SORT_FIELDS = ("inspected_on", "brood_frames", "varroa_count", "beetle_count")


def add_inspection(conn, tag, inspected_on, brood_frames,
                   varroa_count=0, beetle_count=0, notes=""):
    """Record one visit to the hive with this tag and return the new id."""
    hive = get_hive(conn, tag)
    cur = conn.execute(
        "INSERT INTO inspections "
        "(hive_id, inspected_on, brood_frames, varroa_count, beetle_count, notes) "
        "VALUES (?, ?, ?, ?, ?, ?)",
        (hive["id"], inspected_on, brood_frames, varroa_count, beetle_count, notes),
    )
    return cur.lastrowid


def list_inspections(conn, tag=None, sort="inspected_on"):
    """Inspections as dicts, of one hive or of all.

    Sorted by date (oldest first) or, for the other fields, highest first.
    """
    if sort not in SORT_FIELDS:
        raise ValueError("cannot sort by %r" % (sort,))
    sql = (
        "SELECT h.tag, i.inspected_on, i.brood_frames, i.varroa_count, "
        "i.beetle_count, i.notes "
        "FROM inspections i JOIN hives h ON h.id = i.hive_id"
    )
    params = ()
    if tag is not None:
        sql += " WHERE h.tag = ?"
        params = (tag,)
    direction = "ASC" if sort == "inspected_on" else "DESC"
    sql += " ORDER BY i.%s %s, h.tag, i.id" % (sort, direction)
    return [dict(r) for r in conn.execute(sql, params)]
