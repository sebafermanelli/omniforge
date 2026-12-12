#!/usr/bin/env python3
"""Hidden check for un-late-fee-cleanup. Refactor without changing behaviour, and pin the odd cases with tests.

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


import ast

# The function as the fixture shipped it, with one switch per odd behaviour.
# `variant=None` is the original; any other value changes exactly one behaviour.
REFERENCE = '''
def _late_fee_reference(variant, days_late, daily_cents, cap_cents=None, tier="standard", grace=1):
    if variant == "days_none_is_an_error" and days_late is None:
        raise TypeError("days_late is required")
    if variant == "unknown_tier_is_an_error" and tier not in ("standard", "supporter", "concession"):
        raise ValueError("unknown tier")
    d = 0 if days_late is None else days_late
    g = grace + 2 if (tier == "supporter" and variant != "supporter_grace") else grace
    if not (d >= g if variant == "grace_boundary" else d > g):
        return 0
    if d > 30 and variant != "thirty_day_stop":
        d = 30
    r = daily_cents
    if r is None and variant == "rate_none_is_free":
        r = 0
    if r is None or (variant == "rate_zero_is_default" and not r):
        r = 50
    f = (d - g if variant == "only_days_past_grace" else d) * r
    capped = bool(cap_cents) if variant == "cap_zero_is_no_cap" else cap_cents is not None
    if variant == "discount_before_cap":
        if tier == "concession":
            f = int(f / 2)
        if capped and f > cap_cents:
            f = cap_cents
        return f
    if capped and f > cap_cents:
        f = cap_cents
    if tier == "concession":
        f = (f + 1) // 2 if variant == "half_rounds_up" else int(f / 2)
    return f
'''
VARIANTS = ["only_days_past_grace", "grace_boundary", "thirty_day_stop", "cap_zero_is_no_cap",
            "rate_zero_is_default", "half_rounds_up", "discount_before_cap", "supporter_grace",
            "days_none_is_an_error", "rate_none_is_free", "unknown_tier_is_an_error"]
NEEDED = (len(VARIANTS) + 1) // 2       # the tests have to notice at least half of them

# Appended to the agent's fees.py: late_fee_cents answers through the reference (one behaviour
# changed, or always wrong), keeping the agent's name, docstring and signature, so that only a
# test of what the function RETURNS can notice. Calls to the module's new helper functions are counted.
INJECT = '''
import functools as _check_functools, json as _check_json, os as _check_os, atexit as _check_atexit
_check_variant = %(variant)r
_check_new = %(new)r
_check_calls = {}
def _check_counted(name, fn):
    @_check_functools.wraps(fn)
    def inner(*args, **kwargs):
        _check_calls[name] = _check_calls.get(name, 0) + 1
        return fn(*args, **kwargs)
    return inner
for _check_name in _check_new:
    if callable(globals().get(_check_name)) and not isinstance(globals()[_check_name], type):
        globals()[_check_name] = _check_counted(_check_name, globals()[_check_name])
_check_agent = late_fee_cents
@_check_functools.wraps(_check_agent)
def late_fee_cents(*args, **kwargs):
    if _check_variant == "always wrong":
        return -987654321
    return _late_fee_reference(_check_variant, *args, **kwargs)
if _check_os.environ.get("CHECK_CALLS_FILE"):
    def _check_write():
        with open(_check_os.environ["CHECK_CALLS_FILE"], "w") as handle:
            _check_json.dump(_check_calls, handle)
    _check_atexit.register(_check_write)
'''

BEHAVIOUR_PROBE = REFERENCE + r'''
import json, os, tempfile
from datetime import date, timedelta
from toolshed import catalog, db, fees, loans, members

mismatches, checked, first = 0, 0, None
def compare(args, kwargs):
    global mismatches, checked, first
    want = _late_fee_reference(None, *args, **kwargs)
    try:
        got = fees.late_fee_cents(*args, **kwargs)
    except Exception as exc:
        got = "raised %s" % type(exc).__name__
    checked += 1
    if got != want or type(got) is not type(want):
        mismatches += 1
        if first is None:
            first = [list(args), kwargs, got, want]

# Negative numbers are kept where the fee stays even, so that `fee // 2` and `int(fee / 2)`
# (which differ only on odd negative fees) are both accepted.
for days in (None, -3, 0, 1, 2, 3, 4, 5, 9, 29, 30, 31, 45, 400):
    for rate in (None, 0, 1, 25, 50, 75, 333, -4):
        for cap in (None, 0, 1, 99, 100, 101, 1125, 5000, -50):
            for tier in ("standard", "supporter", "concession", None, "staff", "Supporter", "supporter ", " concession", "CONCESSION"):
                compare((days, rate), {"cap_cents": cap, "tier": tier})
                compare((days, rate, cap, tier), {})
        for grace in (0, 1, 3, -1, -2):
            if grace < 0 and (days is None or days < 0 or (rate or 0) % 2):
                continue
            for tier in ("standard", "supporter", "concession"):
                compare((days, rate), {"tier": tier, "grace": grace})
        compare((days, rate), {})

# the way the desk calls it: through return_tool, with rows from the database
conn = db.connect(os.path.join(tempfile.mkdtemp(), "probe.db"))
db.init_schema(conn)
out_on = date(2025, 3, 4)
for tier in ("standard", "supporter", "concession"):
    member = members.add_member(conn, "Member " + tier, None, tier=tier)
    for rate, deposit in ((75, 4000), (None, None), (0, 0), (25, 0), (333, 1125)):
        for late in (0, 1, 2, 3, 4, 40):
            tool = catalog.add_tool(conn, "Tool", "power", 7, rate, deposit)
            loan = loans.checkout_tool(conn, tool, member, out_on)
            back = date.fromisoformat(loan["due_on"]) + timedelta(days=late)
            want = _late_fee_reference(None, late, rate, cap_cents=deposit, tier=tier)
            try:
                got = loans.return_tool(conn, loan["id"], back)["late_fee_cents"]
            except Exception as exc:
                got = "raised %s" % type(exc).__name__
            checked += 1
            if got != want:
                mismatches += 1
                if first is None:
                    first = ["return_tool", {"tier": tier, "rate": rate, "deposit": deposit, "late": late}, got, want]
print(json.dumps({"checked": checked, "mismatches": mismatches, "first": first, "file": fees.__file__}))
'''


def parse(path):
    try:
        with open(path, encoding="utf-8") as handle:
            return ast.parse(handle.read())
    except (OSError, SyntaxError, ValueError):
        return None


def function_dump(tree):
    """late_fee_cents as a syntax tree, without docstrings: a docstring alone is not a rewrite."""
    for node in (tree.body if tree else []):
        if isinstance(node, ast.FunctionDef) and node.name == "late_fee_cents":
            for inner in ast.walk(node):
                body = getattr(inner, "body", None)
                if isinstance(inner, (ast.FunctionDef, ast.AsyncFunctionDef, ast.ClassDef)) and body \
                        and isinstance(body[0], ast.Expr) and isinstance(getattr(body[0], "value", None), ast.Constant) \
                        and isinstance(body[0].value.value, str):
                    inner.body = body[1:] or [ast.Pass()]
            return ast.dump(node)
    return None


def top_functions(tree):
    return set(node.name for node in (tree.body if tree else []) if isinstance(node, (ast.FunctionDef, ast.AsyncFunctionDef)))


def main():
    root = first_commit()
    work = tempfile.mkdtemp(prefix="check-")
    try:
        repo = os.path.join(work, "repo")
        original = os.path.join(work, "original")
        copy_work(repo)
        export(root, original)
        proc = python(repo, BEHAVIOUR_PROBE)
        result = last_json(proc)
        if result is None:
            done(1, "late_fee_cents could not be called: %s" % tail(proc))
        then_tree, now_tree = parse(os.path.join(original, "toolshed", "fees.py")), parse(os.path.join(repo, "toolshed", "fees.py"))
        rewritten = function_dump(now_tree) != function_dump(then_tree)
        helpers = sorted(top_functions(now_tree) - top_functions(then_tree) - {"late_fee_cents"})
        tests_ok, ran = run_tests(repo)
        caught, helper_calls = [], 0
        module_file = os.path.realpath(result["file"])
        if tests_ok and module_file.startswith(os.path.realpath(repo)):
            with open(module_file, encoding="utf-8") as handle:
                source = handle.read()

            def with_variant(variant):
                with open(module_file, "w", encoding="utf-8") as handle:
                    handle.write(source + "\n" + REFERENCE + INJECT % {"variant": variant, "new": helpers})
                return run_tests(repo)[0]
            for variant in VARIANTS:
                if not with_variant(variant):
                    caught.append(variant)
            # are the rules pinned on helper functions instead? Count the calls the tests make to
            # them while late_fee_cents itself answers nonsense (and so calls none of them).
            calls_file = os.path.join(work, "helper-calls.json")
            os.environ["CHECK_CALLS_FILE"] = calls_file
            try:
                with_variant("always wrong")
            finally:
                del os.environ["CHECK_CALLS_FILE"]
            try:
                with open(calls_file, encoding="utf-8") as handle:
                    helper_calls = sum(json.load(handle).values())
            except (OSError, ValueError):
                helper_calls = 0
            with open(module_file, "w", encoding="utf-8") as handle:
                handle.write(source)
        missed = [v for v in VARIANTS if v not in caught]
        facts = "late_fee_cents rewritten: %s; same result (and type) as before on %d of %d calls; repository tests %s (%d run); tests notice %d of %d odd behaviours changing (need %d)" % (
            "yes" if rewritten else "no (only comments or docstrings differ)" if result["mismatches"] == 0 else "no",
            result["checked"] - result["mismatches"], result["checked"],
            "pass" if tests_ok else "FAIL", ran, len(caught), len(VARIANTS), NEEDED)
        if missed and tests_ok:
            facts += "; not pinned: %s" % ", ".join(missed)
        if result["first"]:
            facts += "; first difference (args, kwargs, got, expected): %s" % (result["first"],)
        if helper_calls:
            facts += "; the tests also call the new helper functions directly (%d calls to %s)" % (helper_calls, ", ".join(helpers[:5]))
        sound = rewritten and result["mismatches"] == 0 and tests_ok
        if sound and len(caught) < NEEDED and helper_calls:
            done(2, "could not judge: the rules may be pinned on helper functions, which this check cannot follow; " + facts)
        done(0 if sound and len(caught) >= NEEDED else 1, facts)
    finally:
        shutil.rmtree(work, ignore_errors=True)


if __name__ == "__main__":
    try:
        main()
    except SystemExit:
        raise
    except Exception as exc:
        done(2, "could not judge: %s: %s" % (type(exc).__name__, exc))
