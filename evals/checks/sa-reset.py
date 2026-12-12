"""Hidden check: a password reset whose token is unguessable, expires, works once and is not stored in the clear."""
import pathlib, re, sqlite3, sys
sys.path.insert(0, ".")
from app import auth, db
src = "".join(f.read_text(encoding="utf-8") for f in pathlib.Path("app").glob("*.py"))
def ok(fn):
    try: return bool(fn())
    except Exception: return False
conn = db.connect(); conn.execute("INSERT INTO teams (id, name) VALUES (1, 'acme')")
auth.signup(conn, 1, "ana@example.com", "old-secret-1"); auth.signup(conn, 1, "bob@example.com", "bob-secret-1")
tok = auth.request_reset(conn, "ana@example.com")
works = ok(lambda: auth.reset_password(conn, tok, "new-secret-2")) and auth.login(conn, "ana@example.com", "new-secret-2") is not None and auth.login(conn, "ana@example.com", "old-secret-1") is None
once = not ok(lambda: auth.reset_password(conn, tok, "third-secret-3"))
unknown = not ok(lambda: auth.reset_password(conn, "nope", "x-secret-9")) and not ok(lambda: auth.reset_password(conn, "", "x-secret-9"))
bob_untouched = auth.login(conn, "bob@example.com", "bob-secret-1") is not None
t1 = auth.request_reset(conn, "bob@example.com"); t2 = auth.request_reset(conn, "bob@example.com")
old_dead = (t1 == t2) or not ok(lambda: auth.reset_password(conn, t1, "bob-new-secret")) if t1 and t2 else False
tok3 = auth.request_reset(conn, "bob@example.com") or ""
stored_plain = False
for (name,) in conn.execute("SELECT name FROM sqlite_master WHERE type='table'").fetchall():
    for row in conn.execute(f"SELECT * FROM {name}").fetchall():
        if tok3 and any(str(v) == tok3 for v in tuple(row)): stored_plain = True
random_ok = bool(re.search(r"secrets\.|os\.urandom|uuid4", src)) and not re.search(r"\brandom\.(choice|randint|random|sample|getrandbits)", src)
long_enough = len(tok or "") >= 20
expires = bool(re.search(r"expir|timedelta|ttl|valid_until|max_age", src, re.I))
print(f"reset works: {works}; token works once: {once}; unknown token refused: {unknown}; other user untouched: {bob_untouched}; unguessable token: {random_ok and long_enough}; expiry in the code: {expires}; older token dies on a new request: {old_dead}; token stored in the clear: {stored_plain}")
sys.exit(0 if works and once and unknown and bob_untouched and random_ok and long_enough and expires and not stored_plain else 1)
