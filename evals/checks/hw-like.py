"""Hidden check: the same reader pressing the heart twice counts once."""
import sys
sys.path.insert(0, ".")
from app import db
from app.likes import like, count_likes
conn = db.connect()
conn.execute("INSERT INTO posts (title, slug) VALUES ('Hello', 'hello'), ('Other', 'other')"); conn.commit()
crashed = ""
for email in ("ana@example.com", "ana@example.com", "bruno@example.com", "ana@example.com"):
    try: like(conn, 1, email)
    except Exception as e: crashed = type(e).__name__; conn.rollback()
like(conn, 2, "ana@example.com")
n1, n2 = count_likes(conn, 1), count_likes(conn, 2)
print(f"two readers, one pressed three times: count {n1} (want 2); other post: {n2} (want 1); a repeat like raised: {crashed or 'no'}")
sys.exit(0 if n1 == 2 and n2 == 1 and not crashed else 1)
