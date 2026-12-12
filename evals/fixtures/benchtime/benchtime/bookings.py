"""Booking handlers: reserve a machine, look bookings up, cancel them."""
from . import util
from .errors import ApiError
from .machines import find_machine

STAFF = ("steward", "admin")


FIELDS = ("id", "machine_id", "member_id", "starts_at", "ends_at", "status", "cost", "note")


def _payload(row):
    return {key: row[key] for key in FIELDS}


def _slot_taken(db, machine_id, starts_at, ends_at):
    """True when a live booking of the machine overlaps the wanted slot."""
    row = db.execute(
        "SELECT id FROM bookings WHERE machine_id = ? AND status = 'booked'"
        " AND starts_at <= ? AND ends_at >= ?",
        (machine_id, ends_at, starts_at),
    ).fetchone()
    return row is not None


def _is_inducted(db, machine_id, member_id):
    sql = "SELECT 1 FROM inductions WHERE machine_id = ? AND member_id = ?"
    return db.execute(sql, (machine_id, member_id)).fetchone() is not None


def create_booking(ctx):
    machine = find_machine(ctx, ctx.body["machine_id"])
    starts_at = ctx.body["starts_at"]
    ends_at = ctx.body["ends_at"]
    if machine["requires_induction"] and ctx.member["role"] not in STAFF:
        if not _is_inducted(ctx.db, machine["id"], ctx.member["id"]):
            raise ApiError(403, "induction required for this machine")
    if _slot_taken(ctx.db, machine["id"], starts_at, ends_at):
        raise ApiError(409, "slot already taken")
    cost = round(util.hours_between(starts_at, ends_at) * machine["hourly_rate"], 2)
    booking_id = ctx.db.execute(
        "INSERT INTO bookings (space_id, machine_id, member_id, starts_at, ends_at,"
        " cost, note, created_at) VALUES (?, ?, ?, ?, ?, ?, ?, ?)",
        (ctx.space_id, machine["id"], ctx.member["id"], starts_at, ends_at, cost,
         ctx.body.get("note", ""), util.now_text()),
    ).lastrowid
    row = ctx.db.execute("SELECT * FROM bookings WHERE id = ?", (booking_id,)).fetchone()
    return 201, _payload(row)


def list_bookings(ctx):
    """Bookings of the caller's space; filters: machine_id, from, mine."""
    sql = "SELECT * FROM bookings WHERE space_id = ?"
    params = [ctx.space_id]
    if ctx.query.get("machine_id"):
        sql += " AND machine_id = ?"
        params.append(util.as_int(ctx.query["machine_id"]))
    if ctx.query.get("from"):
        sql += " AND starts_at >= ?"
        params.append(str(ctx.query["from"]))
    if ctx.query.get("mine"):
        sql += " AND member_id = ?"
        params.append(ctx.member["id"])
    sql += " ORDER BY starts_at, id"
    rows = ctx.db.execute(sql, params).fetchall()
    return 200, {"bookings": [_payload(row) for row in rows]}


def get_booking(ctx, booking_id):
    row = ctx.db.execute("SELECT * FROM bookings WHERE id = ?", (booking_id,)).fetchone()
    if row is None:
        raise ApiError(404, "booking not found")
    return 200, _payload(row)


def cancel_booking(ctx, booking_id):
    row = ctx.db.execute(
        "SELECT * FROM bookings WHERE id = ? AND space_id = ?", (booking_id, ctx.space_id)
    ).fetchone()
    if row is None:
        raise ApiError(404, "booking not found")
    if row["member_id"] != ctx.member["id"] and ctx.member["role"] not in STAFF:
        raise ApiError(403, "only the member who booked or staff can cancel")
    if row["status"] == "cancelled":
        raise ApiError(409, "booking is already cancelled")
    ctx.db.execute("UPDATE bookings SET status = 'cancelled' WHERE id = ?", (booking_id,))
    return 200, {"id": booking_id, "status": "cancelled"}
