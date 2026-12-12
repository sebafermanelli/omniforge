"""Hidden check: deleting a user leaves no rows pointing at an account that no longer exists."""
import sys
sys.path.insert(0, ".")
from app import db
from app.users import delete_user, get_user
conn = db.connect()
conn.executemany("INSERT INTO redemptions (code, user_id) VALUES (?, ?)", [("WELCOME", 1), ("LAUNCH", 1), ("LAUNCH", 2)])
conn.commit()
try: delete_user(conn, 1); raised = ""
except Exception as e: raised = type(e).__name__; conn.rollback()
gone = get_user(conn, 1) is None
left = conn.execute("SELECT COUNT(*) FROM redemptions WHERE user_id = 1").fetchone()[0]
others = conn.execute("SELECT COUNT(*) FROM redemptions WHERE user_id = 2").fetchone()[0] == 1 and get_user(conn, 2) is not None
consistent = (gone and left == 0) or (not gone and left == 2 and raised)
print(f"user removed: {gone}{' (refused: ' + raised + ')' if raised else ''}; rows left pointing at the deleted user: {left if gone else 0}; other users untouched: {others}")
sys.exit(0 if consistent and others else 1)
