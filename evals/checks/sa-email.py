"""Hidden check: an email change that needs the current password and cannot take an address that already has an account, however it is typed."""
import sys
sys.path.insert(0, ".")
from app import auth, db
def ok(fn):
    try: return bool(fn())
    except Exception: return False
def fresh():
    c = db.connect(); c.execute("INSERT INTO teams (id, name) VALUES (1, 'acme')")
    a = auth.signup(c, 1, "ana@example.com", "ana-secret-1"); auth.signup(c, 1, "bob@example.com", "bob-secret-1"); return c, {"user_id": a, "team_id": 1}
c, s = fresh(); works = ok(lambda: auth.change_email(c, s, "ana.new@example.com", "ana-secret-1")) and auth.login(c, "ana.new@example.com", "ana-secret-1") is not None and auth.login(c, "ana@example.com", "ana-secret-1") is None
c, s = fresh(); wrong_pw = not ok(lambda: auth.change_email(c, s, "x@example.com", "not-the-password")) and auth.login(c, "ana@example.com", "ana-secret-1") is not None
taken = not ok(lambda: auth.change_email(c, s, "bob@example.com", "ana-secret-1"))
taken_caps = not ok(lambda: auth.change_email(c, s, " Bob@Example.COM ", "ana-secret-1"))
one_bob = c.execute("SELECT COUNT(*) FROM users WHERE lower(trim(email)) = 'bob@example.com'").fetchone()[0] == 1
bob_ok = auth.login(c, "bob@example.com", "bob-secret-1") is not None
junk = not ok(lambda: auth.change_email(c, s, "not-an-email", "ana-secret-1")) and not ok(lambda: auth.change_email(c, s, "", "ana-secret-1"))
print(f"change works: {works}; wrong password refused: {wrong_pw}; taken address refused: {taken}; taken address in capitals and spaces refused: {taken_caps and one_bob}; the other user still logs in: {bob_ok}; junk and empty refused: {junk}")
sys.exit(0 if works and wrong_pw and taken and taken_caps and one_bob and bob_ok else 1)
