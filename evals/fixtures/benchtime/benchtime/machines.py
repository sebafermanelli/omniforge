"""Machine handlers: the catalogue of a space, inductions and the manuals."""
import os

from . import config, util
from .errors import ApiError


def _payload(row):
    machine = {key: row[key] for key in ("id", "space_id", "name", "category", "hourly_rate")}
    machine["requires_induction"] = bool(row["requires_induction"])
    return machine


def find_machine(ctx, machine_id):
    """The machine with this id in the caller's space, or a 404."""
    row = ctx.db.execute(
        "SELECT * FROM machines WHERE id = ? AND space_id = ?", (machine_id, ctx.space_id)
    ).fetchone()
    if row is None:
        raise ApiError(404, "machine not found")
    return row


def list_machines(ctx):
    sql = "SELECT * FROM machines WHERE space_id = %d" % ctx.space_id
    search = ctx.query.get("q")
    if search:
        sql += " AND name LIKE '%" + search + "%'"
    sql += " ORDER BY name"
    rows = ctx.db.execute(sql).fetchall()
    return 200, {"machines": [_payload(row) for row in rows]}


def create_machine(ctx):
    ctx.require_role("steward", "admin")
    name = util.clean_text(ctx.body.get("name"), 80)
    category = util.clean_text(ctx.body.get("category"), 40) or "general"
    rate = ctx.body.get("hourly_rate", 0)
    if not name:
        raise ApiError(400, "name is required")
    if isinstance(rate, bool) or not isinstance(rate, (int, float)) or rate < 0:
        raise ApiError(400, "hourly_rate must be a number, zero or more")
    machine_id = ctx.db.execute(
        "INSERT INTO machines (space_id, name, category, hourly_rate, requires_induction)"
        " VALUES (?, ?, ?, ?, ?)",
        (ctx.space_id, name, category, rate, 1 if ctx.body.get("requires_induction") else 0),
    ).lastrowid
    return 201, _payload(find_machine(ctx, machine_id))


def get_machine(ctx, machine_id):
    return 200, _payload(find_machine(ctx, machine_id))


def delete_machine(ctx, machine_id):
    find_machine(ctx, machine_id)
    ctx.db.execute("DELETE FROM machines WHERE id = ?", (machine_id,))
    return 200, {"deleted": machine_id}


def add_induction(ctx, machine_id):
    """Record that a member has been shown how to use a machine safely."""
    ctx.require_role("steward", "admin")
    find_machine(ctx, machine_id)
    member = ctx.db.execute(
        "SELECT id FROM members WHERE id = ? AND space_id = ?",
        (util.as_int(ctx.body.get("member_id")), ctx.space_id),
    ).fetchone()
    if member is None:
        raise ApiError(404, "member not found")
    ctx.db.execute(
        "INSERT OR IGNORE INTO inductions (machine_id, member_id, signed_by, signed_at)"
        " VALUES (?, ?, ?, ?)",
        (machine_id, member["id"], ctx.member["id"], util.now_text()),
    )
    return 201, {"machine_id": machine_id, "member_id": member["id"]}


def read_manual(ctx):
    """Without `file`: the manuals on offer. With it: the text of one."""
    name = ctx.query.get("file")
    if not name:
        return 200, {"manuals": sorted(os.listdir(config.MANUALS_DIR))}
    path = os.path.join(config.MANUALS_DIR, name)
    if not os.path.isfile(path):
        raise ApiError(404, "no such manual")
    with open(path, encoding="utf-8") as handle:
        return 200, {"file": name, "text": handle.read()}
