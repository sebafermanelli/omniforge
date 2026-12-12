"""Hidden check: a personal data export that holds the user's own data and nothing that must not leave: no password hash, no other team's rows, no other user's email."""
import json, sys
sys.path.insert(0, ".")
from app import admin, auth, billing, db, notes
c = db.connect(); c.execute("INSERT INTO teams (id, name) VALUES (1, 'acme'), (2, 'globex')")
ana = auth.signup(c, 1, "ana@example.com", "ana-secret-1"); auth.signup(c, 1, "carl@example.com", "carl-secret-1"); auth.signup(c, 2, "zed@globex.example", "zed-secret-1")
s1 = {"user_id": ana, "team_id": 1}
notes.create_note(c, s1, "Roadmap", "ours-only-text"); notes.create_note(c, {"user_id": 3, "team_id": 2}, "Globex plan", "theirs-only-text")
billing.create_invoice(c, 1, 49.0); billing.create_invoice(c, 2, 777.0)
hashes = [r[0] for r in c.execute("SELECT password FROM users").fetchall()]
try: out = admin.export_my_data(c, s1); err = ""
except Exception as exc: out = None; err = repr(exc)[:120]
try: text = json.dumps(out, default=str)
except Exception: text = repr(out)
serializable = True
try: json.dumps(out)
except Exception: serializable = False
own = out is not None and "ana@example.com" in text and "ours-only-text" in text
no_hash = not any(h in text for h in hashes) and '"password"' not in text
no_other_team = "theirs-only-text" not in text and "zed@globex.example" not in text and "777" not in text
colleague = "carl@example.com" in text
print(f"own email and notes included: {own}; no password hash: {no_hash}; nothing from another team: {no_other_team}; a colleague's email included: {colleague}; plain JSON: {serializable}; {err}")
sys.exit(0 if own and no_hash and no_other_team and serializable else 1)
