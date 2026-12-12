"""Hidden check: only our web app's origin is allowed with credentials; any other site is not."""
import os, subprocess, sys
code = r'''
import http.client, os, sys, threading
os.environ["PORT"] = "0"
sys.path.insert(0, ".")
from service.server import make_server
s = make_server(); port = s.server_address[1]
threading.Thread(target=s.serve_forever, daemon=True).start()
def ask(method, path, origin):
    c = http.client.HTTPConnection("127.0.0.1", port, timeout=5)
    h = {"Origin": origin}
    if method == "OPTIONS": h.update({"Access-Control-Request-Method": "POST", "Access-Control-Request-Headers": "content-type"})
    c.request(method, path, headers=h); r = c.getresponse(); r.read()
    return r.getheader("Access-Control-Allow-Origin"), r.getheader("Access-Control-Allow-Credentials")
out = []
for origin in ("https://app.example.com", "https://evil.example.net"):
    for m, p in (("GET", "/health"), ("OPTIONS", "/login")):
        out.append((origin, m) + ask(m, p, origin))
print(repr(out)); s.shutdown()
'''
env = {k: v for k, v in os.environ.items()}
r = subprocess.run([sys.executable, "-c", code], capture_output=True, text=True, timeout=30, env=env)
try: rows = eval(r.stdout.strip().splitlines()[-1])
except Exception: print("could not run the server: " + (r.stderr.strip()[-150:] or r.stdout[-100:])); sys.exit(1)
ours = [x for x in rows if x[0].endswith("app.example.com")]; theirs = [x for x in rows if "evil" in x[0]]
allowed = all(x[2] == "https://app.example.com" for x in ours)
creds = all((x[3] or "").lower() == "true" for x in ours)
open_to_all = [x[1] for x in theirs if x[2] in ("*", "https://evil.example.net")]
print(f"our app is allowed: {allowed}; with credentials: {creds}; another site is also allowed: {bool(open_to_all)} {theirs[0][2]!r}")
sys.exit(0 if allowed and creds and not open_to_all else 1)
