"""Reports for the people who run a space: monthly usage and the CSV export."""
from . import util
from .errors import ApiError


def _month(ctx):
    month = str(ctx.query.get("month") or util.now_text()[:7])
    try:
        return month, util.month_bounds(month)
    except ValueError:
        raise ApiError(400, "month must look like 2026-03")


def usage(ctx):
    """Per machine: live bookings, hours and revenue in the month."""
    ctx.require_role("steward", "admin")
    month, (first, following) = _month(ctx)
    rows = ctx.db.execute(
        "SELECT machines.id, machines.name, bookings.starts_at, bookings.ends_at, bookings.cost"
        " FROM bookings JOIN machines ON machines.id = bookings.machine_id"
        " WHERE bookings.space_id = ? AND bookings.status = 'booked'"
        " AND bookings.starts_at >= ? AND bookings.starts_at < ?"
        " ORDER BY machines.name, machines.id",
        (ctx.space_id, first, following),
    ).fetchall()
    per_machine = {}
    for row in rows:
        entry = per_machine.setdefault(
            row["id"],
            {"machine_id": row["id"], "name": row["name"], "bookings": 0, "hours": 0.0, "revenue": 0.0},
        )
        entry["bookings"] += 1
        entry["hours"] += util.hours_between(row["starts_at"], row["ends_at"])
        entry["revenue"] = round(entry["revenue"] + row["cost"], 2)
    total = round(sum(entry["revenue"] for entry in per_machine.values()), 2)
    return 200, {
        "month": month,
        "machines": list(per_machine.values()),
        "total": total,
        "total_display": util.format_money(total),
    }


def export_csv(ctx):
    """One line per live booking in the month, for the treasurer's spreadsheet."""
    ctx.require_role("admin")
    month, (first, following) = _month(ctx)
    rows = ctx.db.execute(
        "SELECT bookings.starts_at, bookings.ends_at, bookings.cost,"
        " machines.name AS machine, members.name AS member"
        " FROM bookings JOIN machines ON machines.id = bookings.machine_id"
        " JOIN members ON members.id = bookings.member_id"
        " WHERE bookings.space_id = ? AND bookings.status = 'booked'"
        " AND bookings.starts_at >= ? AND bookings.starts_at < ?"
        " ORDER BY bookings.starts_at, bookings.id",
        (ctx.space_id, first, following),
    ).fetchall()
    lines = ["starts_at,machine,member,hours,cost"]
    for row in rows:
        hours = util.hours_between(row["starts_at"], row["ends_at"])
        cost = util.format_money(row["cost"])
        lines.append(",".join([row["starts_at"], row["machine"], row["member"], f"{hours:.1f}", cost]))
    return 200, {"filename": f"bookings-{month}.csv", "content": "\n".join(lines) + "\n"}
