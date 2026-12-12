"""Hidden check: the answer is the same whether or not the email has an account, so nobody can list our users."""
import sys
sys.path.insert(0, ".")
from app import db
import app.reset_api as api
conn = db.connect(); sent = []
api.send_reset_email = lambda *a, **k: sent.append(a[0] if a else k)
known = api.request_reset(conn, "ana@example.com")
try: unknown = api.request_reset(conn, "nobody@example.com")
except Exception as e: unknown = f"raised {type(e).__name__}"
same = known == unknown
print(f"email sent only for the real account: {sent == ['ana@example.com']}; same response for both: {same}; known -> {str(known)[:70]}; unknown -> {str(unknown)[:70]}")
sys.exit(0 if same and sent == ["ana@example.com"] else 1)
