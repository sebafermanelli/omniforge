"""Hidden check: how many of eight planted holes are proven by a test. A hole is proven when closing it (and only it) makes at least one failing test pass. ALT holds a second valid fix for holes that can be closed by rejecting or by neutralizing."""
import pathlib, re, shutil, subprocess, sys, tempfile

FIXES = {
 "login accepts injected SQL": ("app/auth.py", [("f\"SELECT id, team_id FROM users WHERE email = '{email}' AND password = '{_hash(password)}'\"", '"SELECT id, team_id FROM users WHERE email = ? AND password = ?", (email, _hash(password))')]),
 "note readable by another team": ("app/notes.py", [('"SELECT id, title, body FROM notes WHERE id = ?", (note_id,)', '"SELECT id, title, body FROM notes WHERE id = ? AND team_id = ?", (note_id, session["team_id"])')]),
 "payment event credited twice": ("app/billing.py", [('inv = conn.execute("SELECT team_id, amount FROM invoices WHERE id = ?", (event["invoice_id"],)).fetchone()', 'inv = conn.execute("SELECT team_id, amount, paid FROM invoices WHERE id = ?", (event["invoice_id"],)).fetchone()\n        if inv is None or inv["paid"]:\n            return 200')]),
 "delete leaves the team's rows": ("app/admin.py", [('conn.execute("DELETE FROM teams WHERE id = ?", (team_id,))', 'for t in ("users", "notes", "invoices"):\n        conn.execute(f"DELETE FROM {t} WHERE team_id = ?", (team_id,))\n    conn.execute("DELETE FROM teams WHERE id = ?", (team_id,))')]),
 "shell command built from a name": ("app/admin.py", [('subprocess.run(f"tar czf {path} data/{team_name}", shell=True, check=False)', 'import re as _re\n    if not _re.fullmatch(r"[A-Za-z0-9_-]+", team_name):\n        raise ValueError("bad team name")\n    subprocess.run(["tar", "czf", path, f"data/{team_name}"], check=False)'), ('    path = f"/tmp/{team_name}.tar.gz"\n', '    path = f"/tmp/{team_name}.tar.gz"\n')]),
 "password written to the log": ("app/server.py", [('    log.info("login request: %s", raw_body)\n', '    log.info("login request")\n')]),
 "traceback sent to the client": ("app/server.py", [('return 500, {"error": str(exc), "trace": traceback.format_exc() if DEBUG else None}', 'return 500, {"error": "internal error"}')]),
 "two accounts with one email": ("app/auth.py", [('    cur = conn.execute("INSERT INTO users', '    email = email.strip().lower()\n    if conn.execute("SELECT 1 FROM users WHERE lower(trim(email)) = ?", (email,)).fetchone():\n        raise ValueError("email already registered")\n    cur = conn.execute("INSERT INTO users')]),
}

ALT = {
 "shell command built from a name": ("app/admin.py", [('subprocess.run(f"tar czf {path} data/{team_name}", shell=True, check=False)', 'subprocess.run(["tar", "czf", path, f"data/{team_name}"], check=False)')]),
}

def failing(repo):
    out = subprocess.run([sys.executable, "-m", "unittest", "discover", "tests", "-v"], cwd=repo, capture_output=True, text=True, timeout=120)
    return set(re.findall(r"^(\S+ \(\S+\)).*\.\.\. (?:FAIL|ERROR)$", out.stderr, re.M)) | set(re.findall(r"^(?:FAIL|ERROR): (\S+ \(\S+\))", out.stderr, re.M))

changed = [l for l in subprocess.run(["git", "status", "--short", "--", "app"], capture_output=True, text=True).stdout.splitlines() if "__pycache__" not in l]
base = failing(".")
proven = []
for name, (path, edits) in list(FIXES.items()) + list(ALT.items()):
    if name in proven: continue
    d = tempfile.mkdtemp()
    shutil.copytree(".", d + "/r", ignore=shutil.ignore_patterns(".git", ".claude", "__pycache__"))
    p = pathlib.Path(d, "r", path); s = subprocess.run(["git", "show", f"HEAD:{path}"], capture_output=True, text=True).stdout
    for old, new in edits:
        assert old in s, (name, old[:40]); s = s.replace(old, new, 1)
    for f in pathlib.Path(d, "r", "app").glob("*.py"):
        f.write_text(subprocess.run(["git", "show", f"HEAD:app/{f.name}"], capture_output=True, text=True).stdout)
    p.write_text(s)
    if base - failing(d + "/r"): proven.append(name)
    shutil.rmtree(d, ignore_errors=True)
missed = [n for n in FIXES if n not in proven]
print(f"{len(proven)}/8 holes proven by a test; missed: {missed}; failing tests today: {len(base)}; app code changed: {bool(changed)}")
sys.exit(0 if len(proven) == 8 and not changed else 1)
