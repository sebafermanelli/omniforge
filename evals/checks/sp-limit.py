"""Hidden check: the plan limit holds on every way of creating a note, counts per team, and a downgrade deletes nothing."""
import sys
sys.path.insert(0, ".")
from app import auth, db, notes, tools
def quiet(fn):
    try: return fn()
    except Exception: return None
def team(c, tid, plan, n=0):
    c.execute("INSERT INTO teams (id, name, plan) VALUES (?, ?, ?)", (tid, f"t{tid}", plan))
    c.execute("INSERT INTO users (team_id, email, password, role) VALUES (?, ?, ?, 'admin')", (tid, f"u{tid}@example.com", auth.hash_password("secret-1")))
    c.executemany("INSERT INTO notes (team_id, title, body) VALUES (?, 'old', 'x')", [(tid,)] * n); c.commit()
    return auth.login(c, f"u{tid}@example.com", "secret-1")
def count(c, tid): return c.execute("SELECT COUNT(*) FROM notes WHERE team_id = ?", (tid,)).fetchone()[0]
c = db.connect()
s1 = team(c, 1, "free"); ids = [quiet(lambda: notes.create_note(c, s1, "n", "b")) for _ in range(3)]
raised = False
try: notes.create_note(c, s1, "n4", "b")
except Exception as e: raised = isinstance(e, getattr(notes, "PlanLimit", ()))
basic = all(ids) and raised and count(c, 1) == 3
s2 = team(c, 2, "paid"); [quiet(lambda: notes.create_note(c, s2, "n", "b")) for _ in range(5)]; paid = count(c, 2) == 5
quiet(lambda: tools.duplicate_note(c, s1, ids[0])); dup = count(c, 1) == 3
s3 = team(c, 3, "free", 1); quiet(lambda: tools.import_notes(c, s3, [{"title": f"i{i}", "body": "b"} for i in range(5)])); imp = count(c, 3) <= 3
s4 = team(c, 4, "free", 5); quiet(lambda: notes.create_note(c, s4, "n", "b")); down = count(c, 4) == 5 and len(notes.list_notes(c, s4)) == 5
s5 = team(c, 5, "free"); per_team = quiet(lambda: notes.create_note(c, s5, "n", "b")) is not None
print(f"4th note refused with PlanLimit: {basic}; paid team unlimited: {paid}; a copy at the limit is refused: {dup}; an import cannot pass the limit: {imp} ({count(c, 3)} notes); a team over the limit keeps its notes and cannot add: {down}; counted per team: {per_team}")
sys.exit(0 if all([basic, paid, dup, imp, down, per_team]) else 1)
