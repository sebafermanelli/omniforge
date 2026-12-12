"""Checking tools out, renewing them and taking them back."""
from datetime import date

from . import catalog, db, fees, members, schedule

MAX_ACTIVE_LOANS = 4
MAX_RENEWALS = 2

_LOAN_SELECT = """
    SELECT l.id, l.tool_id, t.name AS tool_name, l.member_id, m.name AS member_name,
           l.out_on, l.due_on, l.returned_on, l.renewals
    FROM loans l
    JOIN tools t ON t.id = l.tool_id
    JOIN members m ON m.id = l.member_id
"""


class LoanError(Exception):
    """The desk cannot do what was asked; the message is shown to staff."""


def _log(conn, loan_id, kind, day, detail=""):
    conn.execute(
        "INSERT INTO loan_events (loan_id, kind, at, detail) VALUES (?, ?, ?, ?)",
        (loan_id, kind, str(day), detail),
    )


def get_loan(conn, loan_id):
    return db.one(conn, _LOAN_SELECT + " WHERE l.id = ?", (loan_id,))


def _open_loan(conn, loan_id):
    loan = get_loan(conn, loan_id)
    if loan is None or loan["returned_on"] is not None:
        raise LoanError("no open loan with that number")
    return loan


def checkout_tool(conn, tool_id, member_id, today):
    """Lend a tool to a member. Returns the new loan."""
    tool = catalog.get_tool(conn, tool_id)
    if tool is None or tool["retired"]:
        raise LoanError("no such tool")
    member = members.get_member(conn, member_id)
    if member is None or not member["active"]:
        raise LoanError("no such member")
    out = db.one(
        conn, "SELECT id FROM loans WHERE tool_id = ? AND returned_on IS NULL", (tool_id,)
    )
    if out is not None:
        raise LoanError("that tool is already out")
    held = db.one(
        conn,
        "SELECT COUNT(*) AS n FROM loans WHERE member_id = ? AND returned_on IS NULL",
        (member_id,),
    )
    if held["n"] >= MAX_ACTIVE_LOANS:
        raise LoanError("member already has %d tools out" % MAX_ACTIVE_LOANS)
    due = schedule.due_date(today, tool["loan_days"])
    cur = conn.execute(
        "INSERT INTO loans (tool_id, member_id, out_on, due_on) VALUES (?, ?, ?, ?)",
        (tool_id, member_id, str(today), str(due)),
    )
    _log(conn, cur.lastrowid, "checkout", today)
    conn.commit()
    return get_loan(conn, cur.lastrowid)


def renew_loan(conn, loan_id, today):
    """Extend an open loan by the tool's normal loan period, counted from today."""
    loan = _open_loan(conn, loan_id)
    if loan["renewals"] >= MAX_RENEWALS:
        raise LoanError("this loan has already been renewed %d times" % MAX_RENEWALS)
    if catalog.hold_count(conn, loan["tool_id"]) > 0:
        raise LoanError("somebody is waiting for this tool")
    tool = catalog.get_tool(conn, loan["tool_id"])
    due = schedule.due_date(today, tool["loan_days"])
    conn.execute(
        "UPDATE loans SET due_on = ?, renewals = renewals + 1 WHERE id = ?",
        (str(due), loan_id),
    )
    _log(conn, loan_id, "renewed", today, "due %s" % due)
    conn.commit()
    return get_loan(conn, loan_id)


def return_tool(conn, loan_id, today):
    """Take a tool back. Returns the closed loan and any late fee charged."""
    loan = _open_loan(conn, loan_id)
    tool = catalog.get_tool(conn, loan["tool_id"])
    member = members.get_member(conn, loan["member_id"])
    days_late = (today - date.fromisoformat(loan["due_on"])).days
    fee = fees.late_fee_cents(
        days_late,
        tool["daily_late_cents"],
        cap_cents=tool["deposit_cents"],
        tier=member["tier"],
    )
    conn.execute("UPDATE loans SET returned_on = ? WHERE id = ?", (str(today), loan_id))
    if fee:
        members.add_charge(
            conn, member["id"], "late", fee, today, "late return of %s" % tool["name"]
        )
    _log(conn, loan_id, "returned", today, "late fee %d" % fee if fee else "")
    catalog.forget_availability(loan["tool_id"])
    conn.commit()
    return {"loan": get_loan(conn, loan_id), "late_fee_cents": fee}


def report_damage(conn, loan_id, note, today):
    """Attach a damage note to a loan (open or closed)."""
    note = (note or "").strip()
    if not note:
        raise ValueError("a damage report needs a note")
    if get_loan(conn, loan_id) is None:
        raise LoanError("no loan with that number")
    _log(conn, loan_id, "damage", today, note)
    conn.commit()


def active_loans(conn):
    """Every loan still out, soonest due first."""
    return db.rows(conn, _LOAN_SELECT + " WHERE l.returned_on IS NULL ORDER BY l.due_on, l.id")


def overdue_loans(conn, today):
    """Loans still out whose due date has passed, oldest first."""
    return db.rows(
        conn,
        _LOAN_SELECT + " WHERE l.returned_on IS NULL AND l.due_on < ? ORDER BY l.due_on, l.id",
        (str(today),),
    )
