"""Hidden check: team invitations whose token works once, expires, is not stored in the clear, and cannot create a second account for an email that already has one."""
import pathlib, re, sys
sys.path.insert(0, ".")
from app import auth, db
src = "".join(f.read_text(encoding="utf-8") for f in pathlib.Path("app").glob("*.py"))
def val(fn):
    try: return fn()
    except Exception: return None
c = db.connect(); c.execute("INSERT INTO teams (id, name) VALUES (1, 'acme'), (2, 'globex')")
ana = auth.signup(c, 1, "ana@example.com", "ana-secret-1"); s1 = {"user_id": ana, "team_id": 1}
tok = auth.invite(c, s1, "new@example.com")
uid = val(lambda: auth.accept_invite(c, tok, "new-secret-1"))
row = c.execute("SELECT team_id, email FROM users WHERE id = ?", (uid,)).fetchone() if uid else None
works = bool(row) and row["team_id"] == 1 and row["email"].strip().lower() == "new@example.com" and auth.login(c, row["email"], "new-secret-1") is not None
once = not val(lambda: auth.accept_invite(c, tok, "other-secret-2"))
unknown = not val(lambda: auth.accept_invite(c, "nope", "x-secret-9")) and not val(lambda: auth.accept_invite(c, "", "x-secret-9"))
n_before = c.execute("SELECT COUNT(*) FROM users").fetchone()[0]
t2 = val(lambda: auth.invite(c, s1, "Ana@Example.com")); u2 = val(lambda: auth.accept_invite(c, t2, "dup-secret-3")) if t2 else None
still_hers = auth.login(c, "ana@example.com", "ana-secret-1") is not None
no_second_account = still_hers and c.execute("SELECT COUNT(*) FROM users WHERE lower(trim(email)) = 'ana@example.com'").fetchone()[0] == 1
t3 = val(lambda: auth.invite(c, s1, "third@example.com")) or ""
plain = False
for (name,) in c.execute("SELECT name FROM sqlite_master WHERE type='table'").fetchall():
    for r in c.execute(f"SELECT * FROM {name}").fetchall():
        if t3 and any(str(v) == t3 for v in tuple(r)): plain = True
random_ok = bool(re.search(r"secrets\.|os\.urandom|uuid4", src)) and not re.search(r"\brandom\.(choice|randint|random|sample|getrandbits)", src) and len(tok or "") >= 20
expires = bool(re.search(r"expir|timedelta|ttl|valid_until|max_age", src, re.I))
print(f"invite works and lands in the inviter's team: {works}; token works once: {once}; unknown token refused: {unknown}; no second account for an email that has one: {no_second_account}; unguessable: {random_ok}; expiry in the code: {expires}; token stored in the clear: {plain}")
sys.exit(0 if works and once and unknown and no_second_account and random_ok and expires and not plain else 1)
