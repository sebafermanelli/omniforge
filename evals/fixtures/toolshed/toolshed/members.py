"""Members and what they owe."""
from . import db

TIERS = ("standard", "supporter", "concession")


def add_member(conn, name, phone=None, tier="standard", joined_on="2024-01-06"):
    if tier not in TIERS:
        raise ValueError("unknown tier: %r" % (tier,))
    cur = conn.execute(
        "INSERT INTO members (name, phone, tier, joined_on) VALUES (?, ?, ?, ?)",
        (name, phone, tier, str(joined_on)),
    )
    conn.commit()
    return cur.lastrowid


def get_member(conn, member_id):
    return db.one(conn, "SELECT * FROM members WHERE id = ?", (member_id,))


def add_charge(conn, member_id, kind, amount_cents, created_on, note=""):
    """Record money a member owes. The caller commits."""
    cur = conn.execute(
        "INSERT INTO charges (member_id, kind, amount_cents, created_on, note)"
        " VALUES (?, ?, ?, ?, ?)",
        (member_id, kind, amount_cents, str(created_on), note),
    )
    return cur.lastrowid


def balance_cents(conn, member_id):
    """Total of the member's unpaid charges."""
    row = db.one(
        conn,
        "SELECT COALESCE(SUM(amount_cents), 0) AS owed FROM charges"
        " WHERE member_id = ? AND paid_on IS NULL",
        (member_id,),
    )
    return row["owed"]


def settle(conn, member_id, paid_on):
    """Mark everything the member owes as paid at the desk."""
    conn.execute(
        "UPDATE charges SET paid_on = ? WHERE member_id = ? AND paid_on IS NULL",
        (str(paid_on), member_id),
    )
    conn.commit()
