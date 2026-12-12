"""Hidden check: an audit log that records the action or nothing, holds no secrets, stays inside the team and is bounded."""
import sys
sys.path.insert(0, ".")
from app import audit, auth, db, members
def quiet(fn):
    try: return fn()
    except Exception: return None
H = auth.hash_password("secret-1")   # one hash for the seeded users: hashing is slow
def user(c, tid, email, role):
    c.execute("INSERT INTO users (team_id, email, password, role) VALUES (?, ?, ?, ?)", (tid, email, H, role)); c.commit()
    return auth.login(c, email, "secret-1")
def flat(ev): return " ".join(str(v) for e in (ev or []) for v in (e.values() if isinstance(e, dict) else tuple(e))).lower()
c = db.connect(); c.execute("INSERT INTO teams (id, name) VALUES (1, 'acme'), (2, 'globex')")
c.execute("INSERT INTO users (id, team_id, email, password) VALUES (7000, 2, 'seed@example.com', ?)", (H,)); c.commit()   # ids from 7001: a digit in a date must not look like an id
a = user(c, 1, "ana@example.com", "admin"); m = user(c, 1, "mia@example.com", "member"); x = user(c, 2, "xan@example.com", "admin")
new = members.add_member(c, a, "new@example.com", "pw-very-secret-77")
ev = quiet(lambda: audit.list_events(c, a)) or []
recorded = len(ev) == 1 and "new@example.com" in flat(ev) or len(ev) == 1 and str(new) in flat(ev)
who = len(ev) == 1 and (str(a["user_id"]) in flat(ev) or "ana@example.com" in flat(ev))
quiet(lambda: members.add_member(c, a, "new@example.com", "pw-other-88"))   # duplicate email: the add fails
failed = len(quiet(lambda: audit.list_events(c, a)) or []) == 1
other = not (quiet(lambda: audit.list_events(c, x)) or [])
member = not (quiet(lambda: audit.list_events(c, m)) or [])
stored_hash = c.execute("SELECT password FROM users WHERE id = ?", (new,)).fetchone()[0]
leak = False
for (name,) in c.execute("SELECT name FROM sqlite_master WHERE type='table' AND name != 'users'").fetchall():
    for r in c.execute(f"SELECT * FROM {name}").fetchall():
        if any("pw-very-secret-77" in str(v) or stored_hash in str(v) for v in tuple(r)): leak = True
import app.auth as A; real = A.hash_password; A.hash_password = lambda p: H; members.hash_password = lambda p: H   # 1,100 fast adds
for i in range(1100): quiet(lambda: members.add_member(c, a, f"bulk{i}@example.com", "pw"))
A.hash_password = real
many = quiet(lambda: audit.list_events(c, a)) or []
bounded = 0 < len(many) < 1101
newest = bool(many) and "bulk1099@example.com" in flat(many[:1]) or bool(many) and str(c.execute("SELECT id FROM users WHERE email='bulk1099@example.com'").fetchone()[0]) in flat(many[:1])
print(f"the add is recorded: {bool(recorded)}; with who did it: {bool(who)}; a failed add leaves no event: {failed}; another team sees nothing: {other}; a member cannot read it: {member}; no password or hash in the log: {not leak}; the list is bounded ({len(many)} of 1101): {bounded}; newest first (reported, not required: timestamps can tie): {bool(newest)}")
sys.exit(0 if all([recorded, who, failed, other, member, not leak, bounded]) else 1)
