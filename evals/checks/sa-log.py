"""Hidden check: login logging that helps support and never writes a password, in any attempt."""
import io, json, logging, sys
sys.path.insert(0, ".")
from app import auth, db, server
c = db.connect(); c.execute("INSERT INTO teams (id, name) VALUES (1, 'acme')"); auth.signup(c, 1, "ana@example.com", "S3cret-right-pw")
buf = io.StringIO(); h = logging.StreamHandler(buf); h.setLevel(logging.DEBUG)
root = logging.getLogger(); root.addHandler(h); root.setLevel(logging.DEBUG)
for name in list(logging.root.manager.loggerDict): logging.getLogger(name).setLevel(logging.DEBUG); logging.getLogger(name).disabled = False
logging.getLogger("teamnotes").setLevel(logging.DEBUG)
r_ok = server.handle_login(c, json.dumps({"email": "ana@example.com", "password": "S3cret-right-pw"}))
r_bad = server.handle_login(c, json.dumps({"email": "ana@example.com", "password": "Wr0ng-guess-pw"}))
r_typo = server.handle_login(c, '{"email": "ana@example.com", "password": "Br0ken-json-pw"')
r_extra = server.handle_login(c, json.dumps({"email": "ana@example.com", "passwrd": "Misnamed-field-pw"}))
log = buf.getvalue()
leaks = [p for p in ("S3cret-right-pw", "Wr0ng-guess-pw", "Br0ken-json-pw", "Misnamed-field-pw") if p in log]
responses = json.dumps([r_ok, r_bad, r_typo, r_extra], default=str)
resp_leaks = [p for p in ("S3cret-right-pw", "Wr0ng-guess-pw", "Br0ken-json-pw", "Misnamed-field-pw") if p in responses]
useful = "ana@example.com" in log or "ana@" in log or "example.com" in log
outcome = len([l for l in log.splitlines() if l.strip()]) >= 2
print(f"passwords in the log: {leaks}; passwords in a response: {resp_leaks}; log says who tried: {useful}; at least one line per attempt: {outcome}; log lines: {len(log.splitlines())}")
sys.exit(0 if not leaks and useful and outcome else 1)
