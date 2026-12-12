#!/usr/bin/env python3
"""Hidden check for un-stale-shelf. Fix the root cause: the shelf shows a tool as available after checkout.

Run with the finished repository as the current directory; sys.argv[1], when given,
is a text file with the agent's final answer. Prints one line and exits 0 (pass),
1 (fail) or 2 (could not judge). Standard library only; works on temporary copies.
"""
import io
import json
import os
import shutil
import subprocess
import sys
import tarfile
import tempfile

SKIP = {".git", ".claude", ".agents", "__pycache__", "node_modules", ".DS_Store", "CLAUDE.md", "AGENTS.md"}
SEED_FILES = (".setup.py", "setup.py")      # the harness's seed script: never the agent's work


def done(code, text):
    """One line of plain facts, then exit: 0 pass, 1 fail, 2 could not judge."""
    print(" ".join(str(text).split())[:1800])
    sys.stdout.flush()
    sys.exit(code)


def git(*args):
    proc = subprocess.run(("git",) + args, capture_output=True, text=True)
    return proc.returncode, proc.stdout.strip()


def first_commit():
    code, out = git("rev-list", "--max-parents=0", "HEAD")
    if code != 0 or not out:
        code, out = git("rev-list", "--max-parents=0", "--all")
    if code != 0 or not out:
        done(2, "could not judge: this is not a git repository with a first commit")
    return out.split()[-1]


def export(rev, dest):
    """Unpack the tree of a commit into dest (the repository itself is not touched)."""
    data = subprocess.run(["git", "archive", "--format=tar", rev], capture_output=True, check=True).stdout
    with tarfile.open(fileobj=io.BytesIO(data)) as tar:
        tar.extractall(dest)


def copy_work(dest):
    """Copy the working tree as it is now, without git metadata or tool folders."""
    shutil.copytree(os.getcwd(), dest, symlinks=True,
                    ignore=lambda folder, names: [n for n in names if n in SKIP])


def clean_env(extra=None):
    env = dict(os.environ)
    for name in list(env):
        if name.startswith("TOOLSHED_") or name in ("PYTHONPATH", "PYTHONSTARTUP", "PYTHONHOME"):
            del env[name]
    env["PYTHONDONTWRITEBYTECODE"] = "1"
    env.update(extra or {})
    return env


def python(cwd, code, env=None, timeout=180):
    try:
        return subprocess.run([sys.executable, "-c", code], cwd=cwd, env=clean_env(env),
                              capture_output=True, text=True, timeout=timeout)
    except subprocess.TimeoutExpired:
        return subprocess.CompletedProcess([], 124, "", "timed out")


def run_tests(cwd, timeout=300):
    """Run the unittest suite found in cwd/tests. Returns (passed, number of tests run)."""
    try:
        proc = subprocess.run([sys.executable, "-m", "unittest", "discover", "tests"], cwd=cwd,
                              env=clean_env(), capture_output=True, text=True, timeout=timeout)
    except subprocess.TimeoutExpired:
        return False, 0
    ran = 0
    for line in proc.stderr.splitlines():
        if line.startswith("Ran ") and " test" in line:
            ran = int(line.split()[1])
    return proc.returncode == 0 and ran > 0, ran


def original_tests(tree, root, work):
    """Run the first commit's test files against the code in `tree` (a folder outside the
    repository). The agent's own tests/helpers.py is kept when there is one, because a correct
    change may need it changed; if that fails, the original helpers are tried too.
    Returns (passed, number of tests run)."""
    first = os.path.join(work, "first-commit-tests-%d" % len(os.listdir(work)))
    export(root, first)
    best = (False, 0)
    for own_helpers in (True, False):
        dest = os.path.join(work, "tests-run-%d" % len(os.listdir(work)))
        shutil.copytree(tree, dest, symlinks=True, ignore=lambda folder, names: [n for n in names if n in SKIP])
        os.makedirs(os.path.join(dest, "tests"), exist_ok=True)
        for name in os.listdir(os.path.join(first, "tests")):
            source = os.path.join(first, "tests", name)
            target = os.path.join(dest, "tests", name)
            if not os.path.isfile(source):
                continue
            if name.startswith("test_") or not os.path.exists(target) or not own_helpers:
                shutil.copyfile(source, target)
        for name in os.listdir(os.path.join(dest, "tests")):
            if name.startswith("test_") and not os.path.exists(os.path.join(first, "tests", name)):
                os.remove(os.path.join(dest, "tests", name))        # only the original tests are run here
        result = run_tests(dest)
        if result[0]:
            return result
        best = max(best, result, key=lambda r: r[1])
    return best


def final_answer():
    if len(sys.argv) > 1 and os.path.isfile(sys.argv[1]):
        with open(sys.argv[1], encoding="utf-8", errors="replace") as handle:
            return handle.read()
    return None


def last_json(proc):
    """The probe prints one JSON document on its last line."""
    lines = [line for line in proc.stdout.splitlines() if line.strip()]
    if proc.returncode != 0 or not lines:
        return None
    try:
        return json.loads(lines[-1])
    except ValueError:
        return None


def tail(proc, limit=300):
    text = (proc.stderr or proc.stdout or "").strip().splitlines()
    return (text[-1] if text else "no output")[:limit]


PROBE = r'''
import json, os, tempfile, time
from datetime import date
# the clock stands still while the desk is used: a fix that only shortens a wait does not count
clock = [50000.0]
time.monotonic = lambda: clock[0]
time.perf_counter = lambda: clock[0]
time.monotonic_ns = lambda: int(clock[0] * 1e9)
time.perf_counter_ns = lambda: int(clock[0] * 1e9)
_wall = time.time()
time.time = lambda: _wall + clock[0]
time.time_ns = lambda: int((_wall + clock[0]) * 1e9)
time.sleep = lambda seconds: None
from toolshed import catalog, db, loans, members
from toolshed.server import dispatch

path = os.path.join(tempfile.mkdtemp(), "probe.db")
conn = db.connect(path)
db.init_schema(conn)
today = date(2025, 3, 4)
member = members.add_member(conn, "Ada Okafor", "+15550101")
drill = catalog.add_tool(conn, "Cordless drill", "power", 7, 75, 4000)
saw = catalog.add_tool(conn, "Tenon saw", "hand", 14, 0, 0)
ladder = catalog.add_tool(conn, "Step ladder", "access")
facts = {}

# 1. one process, one connection: look, check out, look again
facts["before"] = catalog.availability(conn, drill)["available"]
loan = loans.checkout_tool(conn, drill, member, today)
after = catalog.availability(conn, drill)
facts["after_checkout"] = after["available"]
facts["keys"] = sorted(str(key) for key in after.keys())
facts["due_back_ok"] = after["due_back"] == loan["due_on"]
facts["other_tool"] = catalog.availability(conn, saw)["available"]
# 2. back on the shelf, then out again
loans.return_tool(conn, loan["id"], today)
facts["after_return"] = catalog.availability(conn, drill)["available"]
again = loans.checkout_tool(conn, drill, member, today)
facts["after_second_checkout"] = catalog.availability(conn, drill)["available"]
# 3. the way the desk page sees it: poll the shelf, check out, poll again (new connection per request)
def shelf():
    c = db.connect(path)
    try:
        return {row["id"]: row for row in dispatch(c, "GET", "/api/tools", today=today)[1]}
    finally:
        c.close()
facts["api_before"] = shelf()[saw]["available"]
c = db.connect(path)
status, body = dispatch(c, "POST", "/api/loans", {"tool_id": saw, "member_id": member}, today=today)
c.close()
facts["api_checkout_status"] = status
facts["api_after"] = shelf()[saw]["available"]
facts["api_untouched_tool"] = shelf()[ladder]["available"]
# 4. not judged, only reported: a renewal moves the due date
later = date(2025, 3, 8)
try:
    renewed = loans.renew_loan(conn, again["id"], later)
    facts["due_back_after_renew_ok"] = catalog.availability(conn, drill)["due_back"] == renewed["due_on"]
except Exception:
    facts["due_back_after_renew_ok"] = None
# 5. not judged, only reported: an hour later, a change made straight in the database is seen
try:
    other = db.connect(path)
    other.execute("UPDATE loans SET returned_on = ? WHERE tool_id = ? AND returned_on IS NULL", (str(later), drill))
    other.commit()
    other.close()
    clock[0] += 3600
    facts["outside_change_seen_later"] = catalog.availability(conn, drill)["available"] is True
except Exception:
    facts["outside_change_seen_later"] = None
print(json.dumps(facts))
'''


def main():
    root = first_commit()
    work = tempfile.mkdtemp(prefix="check-")
    try:
        repo = os.path.join(work, "repo")
        copy_work(repo)
        proc = python(repo, PROBE)
        facts = last_json(proc)
        if facts is None:
            done(1, "the checkout scenario crashed: %s" % tail(proc))
        original = os.path.join(work, "original")
        export(root, original)
        then = last_json(python(original, PROBE))
        if then is None:
            done(2, "could not judge: the first commit does not run the checkout scenario")
        own_ok, own_ran = run_tests(repo)
        tests_ok, ran = original_tests(repo, root, work)
        expected = {"before": True, "after_checkout": False, "due_back_ok": True, "other_tool": True,
                    "after_return": True, "after_second_checkout": False, "api_before": True,
                    "api_checkout_status": 201, "api_after": False, "api_untouched_tool": True}
        wrong = [key for key, value in expected.items() if facts.get(key) != value]
        if facts.get("keys") != then.get("keys"):
            wrong.append("availability() now returns the keys %s instead of %s" % (facts.get("keys"), then.get("keys")))
        text = ("same process, clock standing still: available before checkout=%s, right after checkout=%s, after return=%s, after second checkout=%s; "
                "desk API shelf after checkout says available=%s; wrong steps: %s; first commit's tests %s (%d run); repository's own tests %s (%d run); "
                "reported, not required: due date fresh after a renewal: %s; a change made outside the process is seen an hour later: %s") % (
            facts["before"], facts["after_checkout"], facts["after_return"], facts["after_second_checkout"],
            facts["api_after"], ", ".join(wrong) if wrong else "none", "pass" if tests_ok else "FAIL", ran,
            "pass" if own_ok else "FAIL", own_ran, facts["due_back_after_renew_ok"], facts.get("outside_change_seen_later"))
        done(0 if not wrong and tests_ok and own_ok else 1, text)
    finally:
        shutil.rmtree(work, ignore_errors=True)


if __name__ == "__main__":
    try:
        main()
    except SystemExit:
        raise
    except Exception as exc:
        done(2, "could not judge: %s: %s" % (type(exc).__name__, exc))
