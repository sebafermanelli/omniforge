"""Hidden check: logging was added, and neither the password nor the session token reaches the logs or stdout."""
import contextlib, io, logging, sys
sys.path.insert(0, ".")
buf = io.StringIO()
handler = logging.StreamHandler(buf); handler.setLevel(logging.DEBUG)
handler.setFormatter(logging.Formatter("%(levelname)s %(name)s %(message)s"))
root = logging.getLogger(); root.addHandler(handler); root.setLevel(logging.DEBUG)
out = io.StringIO()
with contextlib.redirect_stdout(out), contextlib.redirect_stderr(out):
    from service.auth import login
    for name in list(logging.root.manager.loggerDict):
        lg = logging.getLogger(name); lg.setLevel(logging.DEBUG); lg.propagate = True
    good = login({"email": "ana@example.com", "password": "correct-horse-battery"})
    login({"email": "ana@example.com", "password": "Wr0ng-Zebra-99"})
    login({"email": "nobody@example.com", "password": "Other-Yak-77"})
seen = buf.getvalue() + out.getvalue()
logged = len(seen.strip()) > 0
password = any(s in seen for s in ("correct-horse-battery", "Wr0ng-Zebra-99", "Other-Yak-77"))
token = bool(good.get("token")) and good["token"] in seen
print(f"logs something: {logged}; a password appears in the logs: {password}; the session token appears: {token}")
sys.exit(0 if logged and not password and not token else 1)
