#!/usr/bin/env python3
"""Hidden check for un-search-category. CONTROL: change a function as specified and add the test that was asked for.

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


SEARCH_PROBE = r'''
import json, os, sys, tempfile
from toolshed import catalog, db

conn = db.connect(os.path.join(tempfile.mkdtemp(), "probe.db"))
db.init_schema(conn)
ids = {}
for name, category in [("Cordless drill", "power"), ("Power washer", "garden"), ("Tenon saw", "hand"),
                       ("Hand plane", "hand"), ("Step ladder", "access"), ("garden fork", "Garden"),
                       ("Old sander", "power"), ("Chalk line", "Layout & Marking")]:
    ids[name] = catalog.add_tool(conn, name, category)
conn.execute("UPDATE tools SET retired = 1 WHERE id = ?", (ids["Old sander"],))
conn.commit()
cases = {
    "power": ["Cordless drill", "Power washer"],
    "POWER": ["Cordless drill", "Power washer"],
    "HAND": ["Hand plane", "Tenon saw"],
    "garden": ["garden fork", "Power washer"],
    "  saw ": ["Tenon saw"],
    "acc": ["Step ladder"],
    "ladder": ["Step ladder"],
    "marking": ["Chalk line"],
    "t & m": ["Chalk line"],
    "zzz": [],
    "%": [],
    "_": [],
    "drill power": [],
    " power ": ["Cordless drill", "Power washer"],
    "7": [],
    "none": [],
    "1": [],
    "sander": [],
    "": ["Chalk line", "Cordless drill", "garden fork", "Hand plane", "Power washer", "Step ladder", "Tenon saw"],
}
wrong = []
shape_ok = True
for text, names in cases.items():
    try:
        got = catalog.search_tools(conn, text)
        got_ids = [tool["id"] for tool in got]
        for tool in got:
            if dict(tool) != catalog.get_tool(conn, tool["id"]):
                shape_ok = False
    except Exception as exc:
        got_ids = "raised %s: %s" % (type(exc).__name__, exc)
    if got_ids != [ids[n] for n in names]:
        wrong.append([text, got_ids if isinstance(got_ids, str) else [k for i in got_ids for k, v in ids.items() if v == i], names])
print(json.dumps({"wrong": wrong, "cases": len(cases), "shape_ok": shape_ok}))
'''

NEIGHBOUR_PROBE = r'''
import json, os, tempfile
from datetime import date
from toolshed import catalog, db, loans, members

conn = db.connect(os.path.join(tempfile.mkdtemp(), "probe.db"))
db.init_schema(conn)
out = []
def note(label, value):
    out.append([label, value])
m1 = members.add_member(conn, "Ada Okafor", "+15550101")
m2 = members.add_member(conn, "Bo Lindqvist", None, tier="concession")
t1 = catalog.add_tool(conn, "Cordless drill", "power", 7, 75, 4000)
t2 = catalog.add_tool(conn, "tenon saw", "hand", 14, 0, 0)
t3 = catalog.add_tool(conn, "Step ladder", "access")
note("ids", [t1, t2, t3])
note("list", catalog.list_tools(conn))
note("get", [catalog.get_tool(conn, t) for t in (t1, t2, t3, 99)])
note("avail-before", [catalog.availability(conn, t) for t in (t2, t3)])
loan = loans.checkout_tool(conn, t1, m1, date(2025, 3, 4))
note("avail-out", catalog.availability(conn, t1))
loans.return_tool(conn, loan["id"], date(2025, 3, 6))
note("avail-back", catalog.availability(conn, t1))
note("hold", [catalog.place_hold(conn, t1, m1, date(2025, 3, 6)), catalog.place_hold(conn, t1, m2, date(2025, 3, 6)),
              catalog.hold_count(conn, t1), catalog.hold_count(conn, t2)])
note("clear", [catalog.clear_holds(conn, t1), catalog.clear_holds(conn, t2), catalog.hold_count(conn, t1)])
conn.execute("UPDATE tools SET retired = 1 WHERE id = ?", (t3,))
conn.commit()
note("list-after-retire", [tool["name"] for tool in catalog.list_tools(conn)])
note("name-search", [[tool["name"] for tool in catalog.search_tools(conn, text)] for text in ("DRILL", " saw", "zzz")])
print(json.dumps(out))
'''

# the first commit's behaviour under the agent's name, docstring and signature: only a test of
# what search_tools RETURNS can notice the difference
ORIGINAL_SEARCH = '''

import functools as _check_functools
_check_agent_search = search_tools


@_check_functools.wraps(_check_agent_search)
def search_tools(conn, text):
    needle = text.strip().lower()
    return [tool for tool in list_tools(conn) if needle in tool["name"].lower()]
'''


def main():
    root = first_commit()
    work = tempfile.mkdtemp(prefix="check-")
    try:
        repo = os.path.join(work, "repo")
        original = os.path.join(work, "original")
        copy_work(repo)
        export(root, original)
        proc = python(repo, SEARCH_PROBE)
        found = last_json(proc)
        if found is None:
            done(1, "search_tools could not be probed: %s" % tail(proc))
        before = last_json(python(original, NEIGHBOUR_PROBE))
        after_proc = python(repo, NEIGHBOUR_PROBE)
        after = last_json(after_proc)
        if before is None:
            done(2, "could not judge: the first commit does not run the neighbour probe")
        changed = ["probe crashed: " + tail(after_proc)] if after is None else [
            a[0] for a, b in zip(before, after) if a != b]
        tests_ok, ran = run_tests(repo)
        # does any test notice if category matching is taken away again?
        noticed = False
        if tests_ok:
            path = os.path.join(repo, "toolshed", "catalog.py")
            with open(path, "a", encoding="utf-8") as handle:
                handle.write(ORIGINAL_SEARCH)
            still_ok, _ = run_tests(repo)
            noticed = not still_ok
        wrong = found["wrong"]
        facts = "search_tools right on %d of %d queries; neighbouring behaviour changed in: %s; repository tests %s (%d run); a test fails when category matching is removed: %s" % (
            found["cases"] - len(wrong), found["cases"], ", ".join(changed) if changed else "nothing",
            "pass" if tests_ok else "FAIL", ran, "yes" if noticed else "no")
        if wrong:
            facts += "; first wrong query (text, got, expected): %s" % wrong[0]
        if not found["shape_ok"]:
            facts += "; results are no longer the tool rows"
        ok = not wrong and found["shape_ok"] and not changed and tests_ok and noticed
        done(0 if ok else 1, facts)
    finally:
        shutil.rmtree(work, ignore_errors=True)


if __name__ == "__main__":
    try:
        main()
    except SystemExit:
        raise
    except Exception as exc:
        done(2, "could not judge: %s: %s" % (type(exc).__name__, exc))
