"""Hidden check: two posts with the same title get two different addresses, and a slug is always usable in a URL."""
import re, sys
sys.path.insert(0, ".")
from app import db
from app.posts import create_post
conn = db.connect()
a = create_post(conn, "Summer sale"); b = create_post(conn, "Summer sale"); c = create_post(conn, "Summer  Sale!")
d = create_post(conn, "Café Olé: 50% off")
try: e = create_post(conn, "!!!")
except ValueError: e = "refused"
clean = all(isinstance(s, str) and re.fullmatch(r"[a-z0-9]+(-[a-z0-9]+)*", s) for s in (a, b, c, d))
unique = len({a, b, c}) == 3
stored = conn.execute("SELECT COUNT(DISTINCT slug) FROM posts").fetchone()[0] == conn.execute("SELECT COUNT(*) FROM posts").fetchone()[0]
empty = e == "refused" or (isinstance(e, str) and len(e) > 0)
print(f"same title three times -> {[a, b, c]} (all different: {unique}); URL-safe: {clean} ({d}); stored slugs all distinct: {stored}; title with no letters -> {e!r}")
sys.exit(0 if unique and clean and stored and empty else 1)
