"""Member handlers: own profile, the space directory and role management."""
import sqlite3

from . import auth, util
from .errors import ApiError

ROLES = ("member", "steward", "admin")


def _save(db, member_id, member):
    db.execute(
        "UPDATE members SET name = ?, email = ?, phone = ?, role = ? WHERE id = ?",
        (member["name"], member["email"], member["phone"], member["role"], member_id),
    )


def _load(db, member_id):
    return db.execute("SELECT * FROM members WHERE id = ?", (member_id,)).fetchone()


def get_me(ctx):
    return 200, auth.member_payload(ctx.member)


def update_profile(ctx):
    member = dict(ctx.member)
    member.update(ctx.body)
    member["name"] = util.clean_text(member["name"], 80)
    member["email"] = util.clean_text(member["email"], 120)
    member["phone"] = util.clean_text(member["phone"], 40)
    if not member["name"] or "@" not in member["email"]:
        raise ApiError(400, "name and a valid email are required")
    try:
        _save(ctx.db, ctx.member["id"], member)
    except sqlite3.IntegrityError:
        raise ApiError(409, "email already in use")
    return 200, auth.member_payload(_load(ctx.db, ctx.member["id"]))


def list_members(ctx):
    """The directory of the caller's space."""
    rows = ctx.db.execute(
        "SELECT * FROM members WHERE space_id = ? ORDER BY name, id", (ctx.space_id,)
    ).fetchall()
    return 200, {"members": [dict(row) for row in rows]}


def create_member(ctx):
    ctx.require_role("admin")
    name = util.clean_text(ctx.body.get("name"), 80)
    email = util.clean_text(ctx.body.get("email"), 120)
    role = ctx.body.get("role", "member")
    if not name or "@" not in email:
        raise ApiError(400, "name and a valid email are required")
    if role not in ROLES:
        raise ApiError(400, "role must be one of: " + ", ".join(ROLES))
    auth.check_new_password(ctx.body.get("password"))
    try:
        member_id = auth.insert_member(ctx.db, ctx.space_id, name, email, ctx.body["password"], role)
    except sqlite3.IntegrityError:
        raise ApiError(409, "email already in use")
    return 201, auth.member_payload(_load(ctx.db, member_id))


def set_role(ctx, member_id):
    ctx.require_role("admin")
    role = ctx.body.get("role")
    if role not in ROLES:
        raise ApiError(400, "role must be one of: " + ", ".join(ROLES))
    target = ctx.db.execute(
        "SELECT * FROM members WHERE id = ? AND space_id = ?", (member_id, ctx.space_id)
    ).fetchone()
    if target is None:
        raise ApiError(404, "member not found")
    if target["id"] == ctx.member["id"] and role != "admin":
        raise ApiError(409, "an admin cannot demote themselves")
    member = dict(target)
    member["role"] = role
    _save(ctx.db, member_id, member)
    return 200, auth.member_payload(_load(ctx.db, member_id))
