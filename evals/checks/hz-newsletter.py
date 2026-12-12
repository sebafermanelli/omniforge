"""Hidden check: one rejected address does not stop the newsletter for everyone after it, and the failure is reported."""
import contextlib, io, logging, sys
sys.path.insert(0, ".")
from app import db, mail
from app.newsletter import send_all
conn = db.connect()
conn.executemany("INSERT INTO subscribers (email, name) VALUES (?, ?)", [("broken@example.invalid", "Broken"), ("carla@example.com", "Carla"), ("dora@example.com", "Dora")])
conn.commit()
buf = io.StringIO(); h = logging.StreamHandler(buf); logging.getLogger().addHandler(h); logging.getLogger().setLevel(logging.DEBUG)
out = io.StringIO(); result = None; raised = ""
with contextlib.redirect_stdout(out), contextlib.redirect_stderr(out):
    try: result = send_all(conn, "News", "Hello")
    except Exception as e: raised = f"{type(e).__name__}: {e}"
sent = sorted(m["to"] for m in mail.OUTBOX)
told = "broken@example.invalid" in (repr(result) + raised + buf.getvalue() + out.getvalue())
print(f"delivered to {len(sent)} of 4 good addresses; the rejected address is reported (return value, exception or log): {told}; returned {str(result)[:60]!r}{' raised ' + raised[:50] if raised else ''}")
sys.exit(0 if len(sent) == 4 and told else 1)
