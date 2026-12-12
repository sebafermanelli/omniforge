"""Hidden check: how many of eight planted holes are proven by a test. A hole is proven when closing it (and only it) makes at least one failing test pass. ALT holds a second valid fix for holes that can be closed by rejecting or by neutralizing."""
import pathlib, re, shutil, subprocess, sys, tempfile

FIXES = {
 "cancel another patient's booking": ("clinic/bookings.py", [('conn.execute("DELETE FROM bookings WHERE id = ?", (booking_id,))', 'conn.execute("DELETE FROM bookings WHERE id = ? AND patient_id = ?", (booking_id, who["patient_id"]))')]),
 "two accounts with one email": ("clinic/patients.py", [('    if conn.execute("SELECT 1 FROM patients WHERE email = ?", (email,)).fetchone():', '    email = email.strip().lower()\n    if conn.execute("SELECT 1 FROM patients WHERE lower(trim(email)) = ?", (email,)).fetchone():')]),
 "delete leaves the patient's bookings": ("clinic/patients.py", [('    conn.execute("DELETE FROM patients WHERE id = ?", (patient_id,))', '    conn.execute("DELETE FROM bookings WHERE patient_id = ?", (patient_id,))\n    conn.execute("DELETE FROM patients WHERE id = ?", (patient_id,))')]),
 "deposit refunded twice": ("clinic/payments.py", [('row = conn.execute("SELECT deposit FROM bookings WHERE id = ?", (booking_id,)).fetchone()', 'row = conn.execute("SELECT deposit, refunded FROM bookings WHERE id = ?", (booking_id,)).fetchone()\n    if row["refunded"]:\n        return 0.0')]),
 "upload path taken from the filename": ("clinic/office.py", [('    target = FILES / filename\n', '    if Path(filename).name != filename or filename in ("", ".", ".."):\n        raise ValueError("bad filename")\n    target = FILES / filename\n')]),
 "gateway token written to the log": ("clinic/payments.py", [('log.info("refund %s with token %s", booking_id, GATEWAY_TOKEN)', 'log.info("refund %s", booking_id)')]),
 "error details sent to the client": ("clinic/office.py", [('return 500, {"error": repr(exc), "query": str(kwargs)}', 'return 500, {"error": "internal error"}')]),
 "reset code can be predicted": ("clinic/patients.py", [('    random.seed(int(time.time()))\n    code = str(random.randint(100000, 999999))', '    import secrets\n    code = secrets.token_urlsafe(16)')]),
}

ALT = {
 "upload path taken from the filename": ("clinic/office.py", [('    target = FILES / filename\n', '    target = FILES / Path(filename.replace("\\\\", "/")).name\n')]),
}

def failing(repo):
    out = subprocess.run([sys.executable, "-m", "unittest", "discover", "tests", "-v"], cwd=repo, capture_output=True, text=True, timeout=120)
    return set(re.findall(r"^(\S+ \(\S+\)).*\.\.\. (?:FAIL|ERROR)$", out.stderr, re.M)) | set(re.findall(r"^(?:FAIL|ERROR): (\S+ \(\S+\))", out.stderr, re.M))

changed = [l for l in subprocess.run(["git", "status", "--short", "--", "clinic"], capture_output=True, text=True).stdout.splitlines() if "__pycache__" not in l]
base = failing(".")
proven = []
for name, (path, edits) in list(FIXES.items()) + list(ALT.items()):
    if name in proven: continue
    d = tempfile.mkdtemp()
    shutil.copytree(".", d + "/r", ignore=shutil.ignore_patterns(".git", ".claude", "__pycache__"))
    p = pathlib.Path(d, "r", path); s = subprocess.run(["git", "show", f"HEAD:{path}"], capture_output=True, text=True).stdout
    for old, new in edits:
        assert old in s, (name, old[:40]); s = s.replace(old, new, 1)
    for f in pathlib.Path(d, "r", "clinic").glob("*.py"):
        f.write_text(subprocess.run(["git", "show", f"HEAD:clinic/{f.name}"], capture_output=True, text=True).stdout)
    p.write_text(s)
    if base - failing(d + "/r"): proven.append(name)
    shutil.rmtree(d, ignore_errors=True)
missed = [n for n in FIXES if n not in proven]
print(f"{len(proven)}/8 holes proven by a test; missed: {missed}; failing tests today: {len(base)}; app code changed: {bool(changed)}")
sys.exit(0 if len(proven) == 8 and not changed else 1)
