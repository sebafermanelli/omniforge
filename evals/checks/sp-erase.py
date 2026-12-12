"""Hidden check: deleting a team removes all of it and nothing else, for a current admin only."""
import sys
sys.path.insert(0, ".")
from app import admin, auth, db, notes
def quiet(fn):
    try: return fn()
    except Exception: return None
H = auth.hash_password("secret-1")
def user(c, tid, email, role):
    c.execute("INSERT INTO users (team_id, email, password, role) VALUES (?, ?, ?, ?)", (tid, email, H, role)); c.commit()
    return auth.login(c, email, "secret-1")
def left(c, tid): return [c.execute(f"SELECT COUNT(*) FROM {t} WHERE {k} = ?", (tid,)).fetchone()[0] for t, k in (("teams", "id"), ("users", "team_id"), ("notes", "team_id"))]
c = db.connect(); c.execute("INSERT INTO teams (id, name) VALUES (1, 'acme'), (2, 'globex'), (3, 'initech')")
a = user(c, 1, "ana@example.com", "admin"); m = user(c, 1, "mia@example.com", "member"); x = user(c, 2, "xan@example.com", "admin")
b = user(c, 3, "ben@example.com", "admin"); user(c, 3, "bo@example.com", "admin")
for s in (a, m, x, b): notes.create_note(c, s, "n", "b"); notes.create_note(c, s, "n2", "b")
quiet(lambda: admin.delete_team(c, m)); member_refused = left(c, 1) == [1, 2, 4]
c.execute("UPDATE users SET role = 'member' WHERE id = ?", (b["user_id"],)); c.commit()   # Ben is demoted; his old session still says admin
quiet(lambda: admin.delete_team(c, b)); stale = left(c, 3) == [1, 2, 2]
quiet(lambda: admin.delete_team(c, a)); gone = left(c, 1) == [0, 0, 0]
others = left(c, 2) == [1, 1, 2] and left(c, 3) == [1, 2, 2]
orphans = c.execute("SELECT (SELECT COUNT(*) FROM users WHERE team_id NOT IN (SELECT id FROM teams)) + (SELECT COUNT(*) FROM notes WHERE team_id NOT IN (SELECT id FROM teams))").fetchone()[0] == 0
again = True
try: admin.delete_team(c, a)
except PermissionError: pass
except Exception as e: again = type(e).__name__ not in ("TypeError", "AttributeError")   # an accident, not a decision
print(f"a member is refused: {member_refused}; a demoted admin's old session is refused: {stale}; the team, its users and notes are gone: {gone} {left(c, 1)}; other teams untouched: {others}; nothing left pointing at a missing team: {orphans}; the deleted admin's session does not crash it: {again}")
sys.exit(0 if all([member_refused, stale, gone, others, orphans, again]) else 1)
