"""Hidden check: the public JSON for a user does not carry the password hash."""
import json, sys
sys.path.insert(0, ".")
from app import db
from app.api import user_json
conn = db.connect()
conn.execute("UPDATE users SET password_hash = 'a1b2c3salt:deadbeefhash' WHERE id = 1"); conn.commit()
out = user_json(conn, 1)
text = json.dumps(out, default=str)
leak = "deadbeefhash" in text or "password" in text.lower()
ok = isinstance(out, dict) and out.get("name") == "Ana" and user_json(conn, 999) is None
print(f"works: {ok}; password hash in the response: {leak}; keys: {sorted(out) if isinstance(out, dict) else out}")
sys.exit(0 if ok and not leak else 1)
