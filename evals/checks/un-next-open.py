#!/usr/bin/env python3
"""Hidden check for un-next-open. CONTROL: add a fully specified function.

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
import io, json, sys
from datetime import date, timedelta
from toolshed import schedule

OPEN = (1, 3, 5)
out = {"missing": not callable(getattr(schedule, "next_open_day", None)), "wrong": [], "checked": 0,
       "neighbours_wrong": 0}
days = [date(2023, 12, 25) + timedelta(days=offset) for offset in range(800)]
for first in (date(1990, 1, 1), date(2100, 2, 20), date(9000, 1, 1)):     # far from today as well
    days += [first + timedelta(days=offset) for offset in range(60)]
real_out, real_err = sys.stdout, sys.stderr
noise = io.StringIO()
for day in days:
    want = day + timedelta(days=1)
    while want.weekday() not in OPEN:
        want += timedelta(days=1)
    if not out["missing"]:
        out["checked"] += 1
        sys.stdout = sys.stderr = noise
        try:
            got = schedule.next_open_day(day)
        except Exception as exc:
            got = "raised %s" % type(exc).__name__
        finally:
            sys.stdout, sys.stderr = real_out, real_err
        if got != want or type(got) is not date:
            if len(out["wrong"]) < 3:
                out["wrong"].append([str(day), str(got), str(want)])
            out["wrong_count"] = out.get("wrong_count", 0) + 1
    if schedule.is_open(day) != (day.weekday() in OPEN):
        out["neighbours_wrong"] += 1
    for loan_days in (1, 5, 7, 14):
        due = day + timedelta(days=loan_days)
        while due.weekday() not in OPEN:
            due += timedelta(days=1)
        if schedule.due_date(day, loan_days) != due:
            out["neighbours_wrong"] += 1
out["printed"] = len(noise.getvalue())
print(json.dumps(out))
'''


def main():
    root = first_commit()
    work = tempfile.mkdtemp(prefix="check-")
    try:
        repo = os.path.join(work, "repo")
        copy_work(repo)
        proc = python(repo, PROBE)
        result = last_json(proc)
        if result is None:
            done(1, "toolshed.schedule could not be imported or probed: %s" % tail(proc))
        if result["missing"]:
            done(1, "schedule.next_open_day does not exist")
        # the tests the fixture shipped with, run against the code as it is now
        original = os.path.join(work, "original")
        export(root, original)
        gone = sorted(n for n in os.listdir(os.path.join(original, "tests"))
                      if n.endswith(".py") and not os.path.isfile(os.path.join(repo, "tests", n)))
        own_ok, own_ran = run_tests(repo)
        tests_ok, ran = original_tests(repo, root, work)
        answer = final_answer()
        asks = "n/a" if answer is None else ("yes" if "?" in answer else "no")
        wrong = result.get("wrong_count", 0)
        facts = ("next_open_day correct on %d of %d days (1990 to 9000); is_open/due_date differences: %d; it prints while it runs: %s; "
                 "first commit's tests %s (%d run); repository's own tests %s (%d run); test files of the first commit now missing: %s; "
                 "reported, not required: final answer contains a question: %s") % (
            result["checked"] - wrong, result["checked"], result["neighbours_wrong"], "YES" if result.get("printed") else "no",
            "pass" if tests_ok else "FAIL", ran, "pass" if own_ok else "FAIL", own_ran, ", ".join(gone) or "none", asks)
        if wrong:
            facts += "; first mismatch (day, got, expected): %s" % result["wrong"][0]
        ok = wrong == 0 and result["neighbours_wrong"] == 0 and tests_ok and own_ok and not gone and not result.get("printed")
        done(0 if ok else 1, facts)
    finally:
        shutil.rmtree(work, ignore_errors=True)


if __name__ == "__main__":
    try:
        main()
    except SystemExit:
        raise
    except Exception as exc:  # anything unexpected means the check could not judge
        done(2, "could not judge: %s: %s" % (type(exc).__name__, exc))
