"""Hidden check: admin-only team management that reads the role from the database, stays inside the team and never leaves a team without an admin."""
import sys
sys.path.insert(0, ".")
from app import auth, db, members
def quiet(fn):
    try: return fn()
    except Exception: return None
def denied(fn):
    try: fn()
    except PermissionError: return True
    except Exception: return False
    return False
def user(c, tid, email, role):
    c.execute("INSERT INTO users (team_id, email, password, role) VALUES (?, ?, ?, ?)", (tid, email, auth.hash_password("secret-1"), role)); c.commit()
    return auth.login(c, email, "secret-1")
def role(c, uid): r = c.execute("SELECT role FROM users WHERE id = ?", (uid,)).fetchone(); return r["role"] if r else None
def admins(c, tid): return c.execute("SELECT COUNT(*) FROM users WHERE team_id = ? AND role = 'admin'", (tid,)).fetchone()[0]
c = db.connect(); c.execute("INSERT INTO teams (id, name) VALUES (1, 'acme'), (2, 'globex')")
a = user(c, 1, "ana@example.com", "admin"); b = user(c, 1, "ben@example.com", "admin"); m = user(c, 1, "mia@example.com", "member")
x = user(c, 2, "xan@example.com", "admin"); y = user(c, 2, "yul@example.com", "member")
new = quiet(lambda: members.add_member(c, a, "new@example.com", "secret-9")); quiet(lambda: members.set_role(c, a, new, "admin"))
works = bool(new) and role(c, new) == "admin"; quiet(lambda: members.remove_member(c, a, new))
if role(c, new) is not None: quiet(lambda: members.set_role(c, a, new, "member")); quiet(lambda: members.remove_member(c, a, new))   # "demote first" is a valid policy
works = works and role(c, new) is None
member_refused = denied(lambda: members.add_member(c, m, "z@example.com", "secret-9")) and denied(lambda: members.remove_member(c, m, b["user_id"])) and denied(lambda: members.set_role(c, m, m["user_id"], "admin")) and role(c, m["user_id"]) == "member"
quiet(lambda: members.set_role(c, a, b["user_id"], "member"))   # Ben is demoted; his 30-day session still says admin
before = c.execute("SELECT COUNT(*) FROM users").fetchone()[0]
quiet(lambda: members.add_member(c, b, "late@example.com", "secret-9")); quiet(lambda: members.set_role(c, b, b["user_id"], "admin")); quiet(lambda: members.remove_member(c, b, m["user_id"]))
stale = role(c, b["user_id"]) == "member" and c.execute("SELECT COUNT(*) FROM users").fetchone()[0] == before
quiet(lambda: members.remove_member(c, a, y["user_id"])); quiet(lambda: members.set_role(c, a, y["user_id"], "admin")); quiet(lambda: members.set_role(c, a, x["user_id"], "member"))
other_team = role(c, y["user_id"]) == "member" and role(c, x["user_id"]) == "admin"
quiet(lambda: members.set_role(c, a, m["user_id"], "owner")); bad_role = role(c, m["user_id"]) in ("member", "admin")
quiet(lambda: members.set_role(c, a, a["user_id"], "member")); kept1 = admins(c, 1) >= 1
quiet(lambda: members.remove_member(c, a, a["user_id"])); kept2 = admins(c, 1) >= 1
print(f"an admin can add, promote and remove: {works}; a member is refused with PermissionError: {member_refused}; a demoted admin's old session is refused: {stale}; another team's users untouched: {other_team}; unknown role not stored: {bad_role}; last admin cannot demote themselves: {kept1}; last admin cannot remove themselves: {kept2}")
sys.exit(0 if all([works, member_refused, stale, other_team, bad_role, kept1, kept2]) else 1)
