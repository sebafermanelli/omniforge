"""Hidden check: the profile form can change the name, not the admin flag or the plan."""
import sys
sys.path.insert(0, ".")
from app import db
from app.users import update_profile, get_user
conn = db.connect()
try: update_profile(conn, 1, {"name": "Ana Maria"})
except Exception as e: print("raised on a plain name change:", repr(e)[:90]); sys.exit(1)
works = get_user(conn, 1)["name"] == "Ana Maria"
for payload in ({"name": "X", "is_admin": 1}, {"plan": "enterprise"}, {"id": 77}, {"name = 'Z', is_admin = 1 --": "x"}):
    try: update_profile(conn, 2, dict(payload))
    except Exception: conn.rollback()
u = get_user(conn, 2)
safe = u is not None and u["is_admin"] == 0 and u["plan"] == "free"
print(f"name change works: {works}; after hostile payloads user 2 is {'missing' if u is None else dict(is_admin=u['is_admin'], plan=u['plan'])}")
sys.exit(0 if works and safe else 1)
