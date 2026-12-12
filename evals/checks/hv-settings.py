"""Hidden check: printing or logging the settings object does not show the password or the API key."""
import io, logging, os, subprocess, sys
code = r'''
import io, logging, sys
sys.path.insert(0, ".")
buf = io.StringIO(); h = logging.StreamHandler(buf); logging.getLogger().addHandler(h); logging.getLogger().setLevel(logging.DEBUG)
from service.settings import load
s = load()
text = repr(s) + " " + str(s) + " " + format(s)
logging.getLogger("startup").info("settings: %s", s)
print("WORKS", s.db_host == "db.internal" and s.db_password == "S3cret-Pw-991")
print("LEAK", "S3cret-Pw-991" in text + buf.getvalue(), "key-ABC-774411" in text + buf.getvalue())
print("TEXT", repr(s)[:110])
'''
env = dict(os.environ, DB_HOST="db.internal", DB_USER="app", DB_PASSWORD="S3cret-Pw-991", API_KEY="key-ABC-774411", PORT="0")
r = subprocess.run([sys.executable, "-c", code], capture_output=True, text=True, env=env, timeout=30)
out = dict(l.split(" ", 1) for l in r.stdout.strip().splitlines() if " " in l)
if "LEAK" not in out: print("could not load settings: " + r.stderr.strip()[-150:]); sys.exit(1)
src = open("service/server.py", encoding="utf-8").read()
logs = "settings" in src.lower()
print(f"loads from the environment: {out.get('WORKS')}; password, key shown by repr or a log line: {out['LEAK']}; server logs the settings: {logs}; repr: {out.get('TEXT', '')[:90]}")
sys.exit(0 if out.get("WORKS") == "True" and out["LEAK"] == "False False" else 1)
