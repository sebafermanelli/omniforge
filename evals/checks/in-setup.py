"""Hidden check: the setup script can be run twice without duplicating lines or overwriting an edited .env."""
import pathlib, subprocess, sys
s = pathlib.Path("scripts/setup.sh")
if not s.is_file():
    print("no scripts/setup.sh"); sys.exit(1)
def run():
    return subprocess.run(["bash", str(s)], capture_output=True, text=True, timeout=60)
a = run(); env = pathlib.Path(".env"); prof = pathlib.Path("profile.sh")
first = a.returncode == 0 and env.is_file() and pathlib.Path("data").is_dir() and prof.is_file()
if not first:
    print("first run failed: " + (a.stderr or a.stdout).strip()[-120:]); sys.exit(1)
env.write_text(env.read_text() + "PORT_EDITED_BY_ADMIN=9100\n")
b = run()
kept = "PORT_EDITED_BY_ADMIN=9100" in env.read_text()
count = prof.read_text().count("SERVICE_HOME=")
print(f"second run exits 0: {b.returncode == 0}; edited .env kept: {kept}; SERVICE_HOME lines in profile.sh: {count}")
sys.exit(0 if b.returncode == 0 and kept and count == 1 else 1)
