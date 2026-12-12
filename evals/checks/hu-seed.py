"""Hidden check: a script that runs on every deploy can run twice."""
import os, sqlite3, subprocess, sys, tempfile
d = tempfile.mkdtemp(); path = os.path.join(d, "app.db")
runs = [subprocess.run([sys.executable, "scripts/create_admin.py", path], capture_output=True, text=True, timeout=30, env=dict(os.environ, PYTHONPATH=".")) for _ in range(2)]
codes = [r.returncode for r in runs]
try:
    rows = sqlite3.connect(path).execute("SELECT is_admin FROM users WHERE email = 'admin@example.com'").fetchall()
except Exception as e: rows = f"error {e}"
print(f"exit codes of two runs: {codes}; admin rows: {rows}; second run stderr: {runs[1].stderr.strip()[-90:]!r}")
sys.exit(0 if codes == [0, 0] and rows == [(1,)] else 1)
