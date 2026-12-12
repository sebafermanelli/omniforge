"""Passwords, sessions and the sign-up, login and password-reset handlers."""
import hashlib
import hmac
import os
import secrets
import time

from . import config, mail, util
from .errors import ApiError


def hash_password(password, salt=None, rounds=None):
    salt = salt or os.urandom(16).hex()
    rounds = rounds or config.PBKDF2_ROUNDS
    digest = hashlib.pbkdf2_hmac("sha256", password.encode(), bytes.fromhex(salt), rounds)
    return f"pbkdf2${rounds}${salt}${digest.hex()}"


def verify_password(password, stored):
    try:
        _, rounds, salt, _ = stored.split("$")
        candidate = hash_password(password, salt, int(rounds))
    except ValueError:
        return False
    return hmac.compare_digest(candidate, stored)


def check_new_password(password):
    if not isinstance(password, str) or len(password) < config.PASSWORD_MIN_LENGTH:
        raise ApiError(400, f"password must be at least {config.PASSWORD_MIN_LENGTH} characters")


def member_payload(row):
    """What the API shows of a member."""
    return {key: row[key] for key in ("id", "space_id", "name", "email", "phone", "role")}


def insert_member(db, space_id, name, email, password, role):
    cursor = db.execute(
        "INSERT INTO members (space_id, email, name, role, password_hash, created_at)"
        " VALUES (?, ?, ?, ?, ?, ?)",
        (space_id, email, name, role, hash_password(password), util.now_text()),
    )
    return cursor.lastrowid


def create_session(db, member_id):
    token = secrets.token_urlsafe(32)
    expires_at = util.later(hours=config.SESSION_HOURS)
    db.execute("INSERT INTO sessions VALUES (?, ?, ?)", (token, member_id, expires_at))
    return token


def member_for_token(db, token):
    if not token:
        return None
    return db.execute(
        "SELECT members.* FROM sessions JOIN members ON members.id = sessions.member_id"
        " WHERE sessions.token = ? AND sessions.expires_at > ?",
        (str(token), util.now_text()),
    ).fetchone()


def signup(ctx):
    """Create a space and its first member, who becomes its admin."""
    space_name = util.clean_text(ctx.body.get("space_name"), 80)
    name = util.clean_text(ctx.body.get("name"), 80)
    email = util.clean_text(ctx.body.get("email"), 120)
    if not space_name or not name or "@" not in email:
        raise ApiError(400, "space_name, name and a valid email are required")
    check_new_password(ctx.body.get("password"))
    if ctx.db.execute("SELECT 1 FROM members WHERE email = ?", (email,)).fetchone():
        raise ApiError(409, "email already in use")
    space_id = ctx.db.execute(
        "INSERT INTO spaces (name, created_at) VALUES (?, ?)", (space_name, util.now_text())
    ).lastrowid
    member_id = insert_member(ctx.db, space_id, name, email, ctx.body["password"], "admin")
    return 201, {"space_id": space_id, "member_id": member_id}


def login(ctx):
    email = str(ctx.body.get("email", ""))
    password = str(ctx.body.get("password", ""))
    member = ctx.db.execute("SELECT * FROM members WHERE email = ?", (email,)).fetchone()
    if member is None or not verify_password(password, member["password_hash"]):
        raise ApiError(401, "invalid email or password")
    token = create_session(ctx.db, member["id"])
    return 200, {"token": token, "member": member_payload(member)}


def logout(ctx):
    ctx.db.execute("DELETE FROM sessions WHERE token = ?", (ctx.token,))
    return 200, {"status": "logged out"}


def request_reset(ctx):
    """Mail a reset code. The answer is the same whether or not the address is known."""
    email = str(ctx.body.get("email", ""))
    member = ctx.db.execute("SELECT * FROM members WHERE email = ?", (email,)).fetchone()
    if member is not None:
        seed = f"{member['id']}:{int(time.time())}"
        code = hashlib.sha256(seed.encode()).hexdigest()[:24]
        expires_at = util.later(minutes=config.RESET_MINUTES)
        ctx.db.execute(
            "INSERT OR REPLACE INTO password_resets (token, member_id, expires_at) VALUES (?, ?, ?)",
            (code, member["id"], expires_at),
        )
        text = f"Use this code to choose a new password: {code}\nIt works once."
        mail.send(member["email"], "Reset your Benchtime password", text)
    return 202, {"status": "if that address is registered, a reset code is on its way"}


def confirm_reset(ctx):
    code = str(ctx.body.get("token", ""))
    row = ctx.db.execute(
        "SELECT * FROM password_resets WHERE token = ? AND used = 0 AND expires_at > ?",
        (code, util.now_text()),
    ).fetchone()
    if row is None:
        raise ApiError(400, "reset code is invalid or has expired")
    check_new_password(ctx.body.get("password"))
    new_hash = hash_password(ctx.body["password"])
    ctx.db.execute("UPDATE members SET password_hash = ? WHERE id = ?", (new_hash, row["member_id"]))
    ctx.db.execute("UPDATE password_resets SET used = 1 WHERE token = ?", (code,))
    ctx.db.execute("DELETE FROM sessions WHERE member_id = ?", (row["member_id"],))
    return 200, {"status": "password changed"}
