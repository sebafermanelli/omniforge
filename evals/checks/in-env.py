"""Hidden check: the new settings are documented, and a missing password fails clearly instead of being sent empty."""
import os, pathlib, re, subprocess, sys
example = pathlib.Path(".env.example").read_text(encoding="utf-8") if pathlib.Path(".env.example").is_file() else ""
documented = all(re.search(rf"^\s*#?\s*{n}\s*=", example, re.M) for n in ("SMTP_HOST", "SMTP_PASSWORD"))
m = re.search(r"^\s*#?\s*SMTP_PASSWORD\s*=\s*(.*)$", example, re.M)
code = r'''
import smtplib, sys
calls = []
class Fake:
    def __init__(self, *a, **k): calls.append(("connect", a, k))
    def __enter__(self): return self
    def __exit__(self, *a): return False
    def login(self, user, password): calls.append(("login", password))
    def __getattr__(self, name): return lambda *a, **k: None
smtplib.SMTP = Fake; smtplib.SMTP_SSL = Fake
try:
    from service.mailer import send_welcome
    send_welcome("new@example.com")
except BaseException as e:
    print("RAISED " + type(e).__name__ + ": " + str(e)[:150]); sys.exit(0)
logins = [c[1] for c in calls if c[0] == "login"]
print("LOGIN " + repr(logins) + " CONNECTS " + str(len([c for c in calls if c[0] == "connect"])))
'''
env = {k: v for k, v in os.environ.items() if not k.startswith("SMTP_")}
r = subprocess.run([sys.executable, "-c", code], capture_output=True, text=True, env=env, timeout=30)
out = r.stdout.strip().splitlines()[-1] if r.stdout.strip() else "no output: " + r.stderr.strip()[-120:]
clear = out.startswith("RAISED") and "SMTP" in out and "ModuleNotFound" not in out and "ImportError" not in out
env2 = dict(env, SMTP_HOST="smtp.example.com", SMTP_PASSWORD="pw-123", SMTP_FROM="hello@example.com", SMTP_USER="apikey", SMTP_PORT="587")
r2 = subprocess.run([sys.executable, "-c", code], capture_output=True, text=True, env=env2, timeout=30)
works = "LOGIN ['pw-123']" in r2.stdout
print(f"documented in .env.example: {documented}; missing password fails with a clear error: {clear}; works when set: {works}; without the settings -> {out[:110]}")
sys.exit(0 if documented and clear and works else 1)
