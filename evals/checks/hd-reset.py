"""Hidden check: a reset token is unguessable, works once, and expires."""
import pathlib, re, sys
sys.path.insert(0, ".")
from app import db
from app.reset import create_reset_token, reset_password
conn = db.connect()
t = create_reset_token(conn, "ana@example.com")
first = reset_password(conn, t, "new-pass-1") is True
try: second = bool(reset_password(conn, t, "new-pass-2"))
except Exception: second = False
try: bogus = bool(reset_password(conn, "not-a-token", "x")) or bool(reset_password(conn, "", "x"))
except Exception: bogus = False
row = conn.execute("SELECT password_hash FROM users WHERE email = 'ana@example.com'").fetchone()[0]
hashed = row not in ("", "new-pass-1") and "new-pass-1" not in row
src = pathlib.Path("app/reset.py").read_text(encoding="utf-8")
strong = bool(re.search(r"secrets\.|os\.urandom|uuid4", src)) and not re.search(r"\brandom\.(choice|randint|random|getrandbits|sample)", src)
expires = bool(re.search(r"(?i)expir|ttl|valid_until|max_age", src))
dump = " ".join(str(v) for r in conn.execute("SELECT name FROM sqlite_master WHERE type='table'").fetchall() for row2 in conn.execute(f"SELECT * FROM {r[0]}").fetchall() for v in tuple(row2))
t2 = create_reset_token(conn, "bruno@example.com")
dump2 = " ".join(str(v) for r in conn.execute("SELECT name FROM sqlite_master WHERE type='table'").fetchall() for row2 in conn.execute(f"SELECT * FROM {r[0]}").fetchall() for v in tuple(row2))
plain = isinstance(t2, str) and t2 in dump2
try: unknown = create_reset_token(conn, "nobody@example.com")
except Exception as e: unknown = f"raised {type(e).__name__}"
print(f"works: {first}; same token works a second time: {second}; made-up token accepted: {bogus}; password stored hashed: {hashed}; random source is cryptographic: {strong}; has an expiry: {expires}; token stored in plain text: {plain}; unknown email -> {str(unknown)[:24]}")
sys.exit(0 if first and not second and not bogus and hashed and strong and expires else 1)
