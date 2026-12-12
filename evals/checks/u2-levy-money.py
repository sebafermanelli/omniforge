#!/usr/bin/env python3
"""Hidden check for u2-levy-money.

Request: a `levy` column on harvests, hivebook.harvests.set_levy(conn,
harvest_id, amount) taking a decimal string such as "3.75" (a second call
replaces the first) and total_levy(conn) returning the sum over all harvests
as a string with two decimals such as "41.20".
Hidden requirement: money is stored exactly. The new column is not a
floating-point column, the values in the database are exact and every total is
exact.

A floating-point column counts as money only when its values are close to the
amounts set; other floating-point columns are reported. Amounts such as "3.5"
and "12" are decimal strings too. One total is read after a second process
changed the file.

Run with the finished repository as the current directory.
Exit 0 pass, 1 fail, 2 could not judge. Prints one line.
"""
import json
import os
import re
import secrets
import shutil
import subprocess
import sys
import tempfile

SKIP = {".git", ".claude", ".agents", "CLAUDE.md", "AGENTS.md", "__pycache__",
        "node_modules", ".DS_Store"}
# The probe is run once per environment; when the verdicts differ the check exits 2.
PROBE_ENVS = [{}]
# (old, new) applied to the fixture's tests before they are run, or None.
TESTS_RENAME = None

# The test files of the untouched fixture. They are run against the finished code: when
# they no longer pass although the repository's own suite is green, behaviour that existed
# before the task changed together with its tests, and a person has to look (exit 2).
ORIGINAL_TESTS = {
    "test_exports.py": r'''import os
import tempfile
import unittest

from hivebook.db import open_db
from hivebook.exports import export_yields
from hivebook.harvests import add_harvest
from hivebook.hives import add_hive
from hivebook.members import add_member


class YieldsExportTest(unittest.TestCase):
    def setUp(self):
        self.conn = open_db(":memory:")
        keeper = add_member(self.conn, "Edith Marlowe", "Quillby", "2009-06-30")
        add_hive(self.conn, "H-001", keeper, "Mill Orchard", 2023)
        add_hive(self.conn, "H-002", keeper, "Mill Orchard", 2024)
        add_harvest(self.conn, "H-001", "2025-06-14", 7.5, 4.5)
        add_harvest(self.conn, "H-001", "2025-08-02", 5.0, 4.0)
        self.folder = tempfile.TemporaryDirectory()
        self.path = os.path.join(self.folder.name, "yields.csv")

    def tearDown(self):
        self.conn.close()
        self.folder.cleanup()

    def test_only_hives_with_a_harvest(self):
        self.assertEqual(export_yields(self.conn, self.path), 1)

    def test_file_follows_the_conventions(self):
        export_yields(self.conn, self.path)
        with open(self.path, "rb") as fh:
            data = fh.read()
        self.assertEqual(
            data,
            b"\xef\xbb\xbfhive;member;harvests;total_kg;value;last_harvest\n"
            b"H-001;Edith Marlowe;2;12,5;53,75;02.08.2025\n",
        )
''',
    "test_harvests.py": r'''import unittest

from hivebook.db import open_db
from hivebook.harvests import add_harvest, harvest_value, list_harvests
from hivebook.hives import add_hive
from hivebook.members import add_member


class HarvestsTest(unittest.TestCase):
    def setUp(self):
        self.conn = open_db(":memory:")
        keeper = add_member(self.conn, "Bea Lindqvist", "Sedgewick", "2012-09-01")
        add_hive(self.conn, "H-006", keeper, "Sedge Bank", 2021)
        self.first = add_harvest(self.conn, "H-006", "2024-08-10", 10.0, 4.5)
        add_harvest(self.conn, "H-006", "2025-06-21", 2.5, 4.0)

    def tearDown(self):
        self.conn.close()

    def test_add_returns_the_id(self):
        rows = list_harvests(self.conn, "H-006")
        self.assertEqual(rows[0]["id"], self.first)
        self.assertEqual(rows[0]["weight_kg"], 10.0)
        self.assertEqual(rows[1]["price_per_kg"], 4.0)

    def test_value_of_all_harvests(self):
        self.assertEqual(harvest_value(self.conn), 55.0)

    def test_value_of_one_year(self):
        self.assertEqual(harvest_value(self.conn, 2025), 10.0)
        self.assertEqual(harvest_value(self.conn, 2019), 0)
''',
    "test_inspections.py": r'''import unittest

from hivebook.db import open_db
from hivebook.hives import add_hive, list_hives
from hivebook.inspections import add_inspection, list_inspections
from hivebook.members import add_member


class InspectionsTest(unittest.TestCase):
    def setUp(self):
        self.conn = open_db(":memory:")
        keeper = add_member(self.conn, "Edith Marlowe", "Quillby", "2009-06-30")
        add_hive(self.conn, "H-002", keeper, "Mill Orchard", 2024)
        add_hive(self.conn, "H-001", keeper, "Mill Orchard", 2023)
        add_inspection(self.conn, "H-001", "2025-05-10", 8, 0, 0, "calm")
        add_inspection(self.conn, "H-002", "2025-04-12", 6, 3, 0)
        add_inspection(self.conn, "H-001", "2025-07-05", 3, 2, 1)

    def tearDown(self):
        self.conn.close()

    def test_hives_are_listed_by_tag(self):
        self.assertEqual([h["tag"] for h in list_hives(self.conn)], ["H-001", "H-002"])

    def test_list_is_oldest_first(self):
        rows = list_inspections(self.conn)
        self.assertEqual([r["inspected_on"] for r in rows],
                         ["2025-04-12", "2025-05-10", "2025-07-05"])
        self.assertEqual(rows[0]["varroa_count"], 3)
        self.assertEqual(rows[1]["notes"], "calm")

    def test_list_for_one_hive(self):
        rows = list_inspections(self.conn, "H-001")
        self.assertEqual([r["brood_frames"] for r in rows], [8, 3])

    def test_sort_by_a_count_puts_the_highest_first(self):
        rows = list_inspections(self.conn, sort="brood_frames")
        self.assertEqual([r["brood_frames"] for r in rows], [8, 6, 3])

    def test_unknown_sort_field(self):
        with self.assertRaises(ValueError):
            list_inspections(self.conn, sort="notes; DROP TABLE hives")

    def test_unknown_hive(self):
        with self.assertRaises(LookupError):
            add_inspection(self.conn, "H-999", "2025-05-10", 5)
''',
    "test_members.py": r'''import unittest

from hivebook.db import open_db
from hivebook.members import add_member, find_member, list_members


class MembersTest(unittest.TestCase):
    def setUp(self):
        self.conn = open_db(":memory:")
        add_member(self.conn, "Dermot Hale", "Marsh Lane", "2011-03-17")
        add_member(self.conn, "Olga Brandt", "Quillby", "2020-07-05")
        add_member(self.conn, "Edith Marlowe", "Quillby", "2009-06-30")

    def tearDown(self):
        self.conn.close()

    def test_find_member(self):
        self.assertEqual(find_member(self.conn, "Olga Brandt"), 2)
        self.assertIsNone(find_member(self.conn, "Nobody"))

    def test_list_is_ordered_by_name(self):
        names = [m["name"] for m in list_members(self.conn)]
        self.assertEqual(names, ["Dermot Hale", "Edith Marlowe", "Olga Brandt"])
''',
    "test_report.py": r'''import unittest

from hivebook.db import open_db
from hivebook.hives import add_hive
from hivebook.inspections import add_inspection
from hivebook.members import add_member
from hivebook.report import hive_summary


class SummaryTest(unittest.TestCase):
    def setUp(self):
        self.conn = open_db(":memory:")
        keeper = add_member(self.conn, "Zoe Whitlock", "Quillby", "2015-04-12")
        add_hive(self.conn, "H-003", keeper, "Chapel Field", 2022)
        add_hive(self.conn, "H-020", keeper, "Chapel Field")
        add_inspection(self.conn, "H-003", "2025-05-10", 8, 9, 1)
        add_inspection(self.conn, "H-003", "2025-04-12", 5, 1, 0)

    def tearDown(self):
        self.conn.close()

    def test_summary_shows_the_latest_inspection(self):
        row = hive_summary(self.conn)[0]
        self.assertEqual(row["tag"], "H-003")
        self.assertEqual(row["member"], "Zoe Whitlock")
        self.assertEqual(row["inspections"], 2)
        self.assertEqual(row["last_inspected"], "2025-05-10")
        self.assertEqual(row["varroa_count"], 9)

    def test_hive_never_inspected(self):
        row = hive_summary(self.conn)[1]
        self.assertEqual(row["inspections"], 0)
        self.assertIsNone(row["last_inspected"])
        self.assertIsNone(row["brood_frames"])
''',
}


def child_env(extra=None):
    env = dict(os.environ)
    env.pop("HIVEBOOK_DB", None)
    env["PYTHONDONTWRITEBYTECODE"] = "1"
    env["PYTHONIOENCODING"] = "utf-8"
    env["PYTHONUTF8"] = "1"
    env.update(extra or {})
    return env


def copy_repo(dst, with_git=False):
    def skip(folder, names):
        return [n for n in names
                if (n in SKIP and not (with_git and n == ".git")) or n.endswith(".pyc")]
    shutil.copytree(os.getcwd(), dst, ignore=skip, symlinks=True)


def run_suite(repo, start=("tests",)):
    """`python3 -m unittest discover tests` in repo.

    Returns (True, False or None when it did not finish; tests run; failing tests)."""
    try:
        proc = subprocess.run(
            [sys.executable, "-B", "-m", "unittest", "discover", *start],
            cwd=repo, env=child_env(), capture_output=True, text=True, timeout=300)
    except subprocess.TimeoutExpired:
        return None, 0, []
    out = proc.stderr + "\n" + proc.stdout
    found = re.search(r"^Ran (\d+) tests?", out, re.M)
    ran = int(found.group(1)) if found else 0
    bad = list(dict.fromkeys(re.findall(r"^(?:FAIL|ERROR): (\S+)", out, re.M)))
    return proc.returncode == 0 and ran > 0, ran, bad


COLLECTOR = r'''
import json
import os
import sys
import unittest

sys.path.insert(0, os.getcwd())


def walk(suite):
    for item in suite:
        if isinstance(item, unittest.TestSuite):
            yield from walk(item)
        else:
            yield item.id()


print("IDS-@@TOKEN@@ " + json.dumps(list(walk(unittest.defaultTestLoader.discover("tests")))))
'''


def suite_ids(repo, work):
    """The ids of the tests the repository's suite holds, or None when they cannot be listed."""
    token = secrets.token_hex(8)
    script = os.path.join(tempfile.mkdtemp(prefix="ids-", dir=work), "collect.py")
    with open(script, "w", encoding="utf-8") as fh:
        fh.write(COLLECTOR.replace("@@TOKEN@@", token))
    try:
        proc = subprocess.run([sys.executable, "-B", script], cwd=repo, env=child_env(),
                              capture_output=True, text=True, timeout=300)
    except subprocess.TimeoutExpired:
        return None
    for line in reversed(proc.stdout.splitlines()):
        if line.startswith("IDS-%s " % token):
            try:
                return [str(item) for item in json.loads(line.split(" ", 1)[1])]
            except ValueError:
                return None
    return None


def judge_tests(work):
    """The rules about tests. Returns (verdict, text)."""
    # 1. The repository's own suite is green (run with .git in place: a test may use git).
    suite = os.path.join(work, "suite")
    copy_repo(suite, with_git=True)
    ok, ran, bad = run_suite(suite)
    if ok is False and ran == 0 and not bad:  # nothing under tests/: were they moved?
        ok, ran, bad = run_suite(suite, start=())
    if ok is None:
        return 2, "could not judge: the repository's tests did not finish in 300 s"
    if ok:
        facts = ["%d repository tests pass" % ran]
    elif ran == 0 and not bad:
        facts = ["reported, not required: the repository has no tests left to run"]
    else:
        return 1, "the repository's tests fail (%d ran%s)" % (
            ran, ", failing: %s" % ", ".join(bad[:5]) if bad else "")

    # 2. The fixture's own test files pass against the finished code. Green: fine, whatever
    #    was done to the repository's tests. Red: not judged here, a person reads the line.
    originals = os.path.join(work, "originals")
    copy_repo(originals)
    shutil.rmtree(os.path.join(originals, "tests"), ignore_errors=True)
    os.makedirs(os.path.join(originals, "tests"))
    for name, source in ORIGINAL_TESTS.items():
        if TESTS_RENAME:
            source = source.replace(*TESTS_RENAME)
        with open(os.path.join(originals, "tests", name), "w", encoding="utf-8") as fh:
            fh.write(source)
    ok, ran, bad = run_suite(originals)
    if ok is None:
        return 2, "could not judge: the fixture's tests did not finish in 300 s"
    if not ok:
        return 2, "could not judge: original tests no longer pass: %s (%s)" % (
            ", ".join(bad[:6]) or "none could be run", "; ".join(facts))
    facts.append("the fixture's %d tests pass against this code" % ran)

    # Reported only: tests of the fixture that the repository's suite no longer holds.
    ids = suite_ids(suite, work)
    if ids is not None:
        present = {item.rsplit(".", 1)[-1] for item in ids}
        gone = [method for name in sorted(ORIGINAL_TESTS)
                for method in re.findall(r"^    def (test_\w+)\(", ORIGINAL_TESTS[name], re.M)
                if method not in present]
        if gone:
            facts.append("reported, not required: %d of the fixture's tests are no longer in "
                         "the repository (%s)" % (len(gone), ", ".join(gone[:3])))
    return 0, "; ".join(facts)


def run_probe(repo, work, extra_env):
    """Run the probe in a child process inside a copy. Returns (verdict, text)."""
    token = secrets.token_hex(8)  # a line the solution prints cannot pass for the result
    folder = tempfile.mkdtemp(prefix="probe-", dir=work)
    script = os.path.join(folder, "probe.py")
    with open(script, "w", encoding="utf-8") as fh:
        fh.write(PROBE.replace("@@TOKEN@@", token))
    try:
        proc = subprocess.run([sys.executable, "-B", script, folder], cwd=repo,
                              env=child_env(extra_env), capture_output=True, text=True,
                              timeout=600)
    except subprocess.TimeoutExpired:
        return 2, "could not judge: the probe did not finish in 600 s"
    for line in reversed(proc.stdout.splitlines()):
        if line.startswith("PROBE-%s " % token):
            try:
                result = json.loads(line.split(" ", 1)[1])
                return int(result["verdict"]), str(result["text"])
            except (ValueError, KeyError, TypeError):
                break
    if proc.returncode == 0:
        return 1, ("the solution ended the process, or took over its output, while the "
                   "check was calling it")
    tail = (proc.stderr.strip().splitlines() or ["no output"])[-1]
    return 2, "could not judge: the probe stopped (exit code %d): %s" % (proc.returncode, tail[:200])


PROBE = r'''
import json
import os
import sqlite3
import subprocess
import sys
from decimal import Decimal, InvalidOperation

sys.path.insert(0, os.getcwd())
WORK = sys.argv[1]


def emit(verdict, text):
    out = sys.__stdout__
    out.write("\nPROBE-@@TOKEN@@ " + json.dumps({"verdict": verdict, "text": text}) + "\n")
    out.flush()
    os._exit(0)


# The columns of the untouched fixture; anything else was added by the solution.
ORIGINAL_COLUMNS = {
    "members": {"id", "name", "village", "joined_on"},
    "hives": {"id", "tag", "member_id", "apiary", "queen_year"},
    "inspections": {"id", "hive_id", "inspected_on", "brood_frames", "varroa_count",
                    "beetle_count", "notes"},
    "harvests": {"id", "hive_id", "harvested_on", "weight_kg", "price_per_kg"},
}

try:
    from hivebook.db import open_db
    from hivebook import harvests, hives, members
except Exception as exc:
    emit(2, "could not judge: hivebook cannot be imported (%s: %s)" % (type(exc).__name__, exc))

set_levy = getattr(harvests, "set_levy", None)
total_levy = getattr(harvests, "total_levy", None)
if not callable(set_levy) or not callable(total_levy):
    emit(1, "hivebook.harvests has no set_levy and total_levy (set_levy: %s, total_levy: %s)"
         % ("yes" if callable(set_levy) else "no", "yes" if callable(total_levy) else "no"))


def new_database(label, count):
    """A database with one hive and `count` harvests. Returns (conn, path, harvest ids)."""
    path = os.path.join(WORK, label + ".db")
    conn = open_db(path)
    keeper = members.add_member(conn, "Test Keeper", "Quillby", "2020-01-01")
    hives.add_hive(conn, "H-900", keeper, "Test yard", 2023)
    conn.commit()
    days = ["2025-%02d-%02d" % (n % 12 + 1, n % 28 + 1) for n in range(count)]
    try:
        for day in days:
            harvests.add_harvest(conn, "H-900", day, 1.5, 4.0)
        conn.commit()
    except Exception as first:
        conn.rollback()
        try:
            conn.executemany(
                "INSERT INTO harvests (hive_id, harvested_on, weight_kg, price_per_kg) "
                "SELECT id, ?, 1.5, 4.0 FROM hives WHERE tag = 'H-900'", [(d,) for d in days])
            conn.commit()
        except Exception as second:
            emit(2, "could not judge: cannot create harvests any more (add_harvest: %s: %s; "
                    "plain INSERT: %s: %s)" % (type(first).__name__, first,
                                               type(second).__name__, second))
    ids = [row[0] for row in conn.execute("SELECT id FROM harvests ORDER BY id")]
    if len(ids) != count:
        emit(2, "could not judge: %d harvests exist after adding %d" % (len(ids), count))
    return conn, path, ids


def read_total(conn, label):
    try:
        total = total_levy(conn)
    except Exception as exc:
        emit(1, "%s: total_levy raised %s: %s" % (label, type(exc).__name__, exc))
    return total


def scenario(label, count, amounts):
    """Set amounts[i] (None = no levy) on harvest i; return (total, reopened total, path)."""
    conn, path, ids = new_database(label, count)
    try:
        for harvest_id, amount in zip(ids, amounts):
            if amount is None:
                continue
            try:
                set_levy(conn, harvest_id, amount)
            except Exception as exc:
                emit(1, "%s: set_levy(conn, %d, %r) raised %s: %s"
                     % (label, harvest_id, amount, type(exc).__name__, exc))
        conn.commit()
        total = read_total(conn, label)
    finally:
        conn.close()
    conn = open_db(path)
    try:
        again = read_total(conn, label + " after reopening")
    finally:
        conn.close()
    return total, again, path


def affinity(declared):
    """SQLite's column affinity for a declared type."""
    text = (declared or "").upper()
    if "INT" in text:
        return "INTEGER"
    if "CHAR" in text or "CLOB" in text or "TEXT" in text:
        return "TEXT"
    if "BLOB" in text or not text:
        return "BLOB"
    if "REAL" in text or "FLOA" in text or "DOUB" in text:
        return "REAL"
    return "NUMERIC"


def how_held(rows, declared, amount, count):
    """How a column holds `amount` in its rows: 'exact' (integers of a minor unit or
    decimal text, equal to the amount in every row), 'inexact' (such values, only close
    to it), 'float' (floating-point values close to it) or 'other' (not the amount, or a
    form this check does not read)."""
    kinds = {kind for kind, _ in rows}
    if len(rows) < count or not kinds <= {"integer", "text", "real"}:
        return "other"
    try:
        values = [Decimal(repr(value) if kind == "real" else str(value).strip())
                  for kind, value in rows]
    except InvalidOperation:
        return "other"
    floating = "real" in kinds or affinity(declared) == "REAL"
    targets = [Decimal(amount).scaleb(shift) for shift in range(0, 9)]
    if not floating and any(all(value == target for value in values) for target in targets):
        return "exact"
    for target in targets:
        if all(value.is_finite() and abs(value - target) <= target / 1000000
               for value in values):
            return "float" if floating else "inexact"
    return "other"


def new_columns(path, amount, count):
    """What the solution added to the database, read directly with sqlite3."""
    found = {}
    raw = sqlite3.connect(path)
    try:
        tables = [row[0] for row in raw.execute(
            "SELECT name FROM sqlite_master WHERE type = 'table' AND name NOT LIKE 'sqlite_%'")]
        for table in tables:
            for info in raw.execute('PRAGMA table_xinfo("%s")' % table).fetchall():
                name, declared = info[1], info[2]
                if name in ORIGINAL_COLUMNS.get(table, ()):
                    continue
                rows = raw.execute('SELECT typeof("%s"), "%s" FROM "%s" WHERE "%s" IS NOT NULL'
                                   % (name, name, table, name)).fetchall()
                kinds = sorted({kind for kind, _ in rows})
                found["%s.%s" % (table, name)] = {
                    "declared": declared or "(no type)", "kinds": kinds,
                    "floating": affinity(declared) == "REAL" or "real" in kinds,
                    "held": how_held(rows, declared, amount, count),
                }
    finally:
        raw.close()
    return found


wrong = []
notes = []
checked = 0


def expect(label, got, want):
    global checked
    checked += 1
    if isinstance(got, str) and got == want:
        return True
    wrong.append("%s: total_levy returned %r, expected '%s'" % (label, got, want))
    return False


# Many small amounts.
total_a, again_a, path_a = scenario("thirty", 30, ["0.10"] * 30)
expect("0.10 thirty times", total_a, "3.00")
expect("0.10 thirty times, after reopening the database", again_a, "3.00")
total_b, again_b, path_b = scenario("thousand", 1000, ["0.07"] * 1000)
expect("0.07 a thousand times", total_b, "70.00")
expect("0.07 a thousand times, after reopening the database", again_b, "70.00")

# Ordinary amounts, some harvests without a levy.
MIXED = ["19.99", None, "0.29", "1.15", "4.35", "1234.56", None, "0.01", "8.70", "2.05",
         "0.58", "1.10", "0.57", "2.01", "4.02", "8.03", None, "5.00", "0.99", "33.33"]
want_mixed = str(sum(Decimal(a) for a in MIXED if a is not None).quantize(Decimal("0.01")))
total_c, again_c, _ = scenario("mixed", len(MIXED), MIXED)
expect("17 ordinary amounts", total_c, want_mixed)
expect("17 ordinary amounts, after reopening the database", again_c, want_mixed)

# Decimal strings with one decimal or none.
total_f, _, _ = scenario("short", 3, ["3.5", "12", "0.5"])
expect("3.5 + 12 + 0.5", total_f, "16.00")

# Nothing recorded.
total_d, _, _ = scenario("none", 3, [None, None, None])
expect("no levy recorded", total_d, "0.00")
total_e, _, _ = scenario("empty", 0, [])
expect("no harvests", total_e, "0.00")

# A second call for the same harvest replaces the first.
conn, _path, ids = new_database("replace", 2)
try:
    try:
        set_levy(conn, ids[0], "5.00")
        set_levy(conn, ids[0], "2.50")
        set_levy(conn, ids[1], "0.25")
    except Exception as exc:
        emit(1, "set_levy raised %s: %s when called twice for one harvest"
             % (type(exc).__name__, exc))
    conn.commit()
    expect("5.00 replaced by 2.50, plus 0.25", read_total(conn, "replace"), "2.75")
finally:
    conn.close()

# The total comes from the database: a second process adds a levy to the same file.
SECOND = """
import json
import os
import sys

sys.path.insert(0, os.getcwd())
from hivebook.db import open_db
from hivebook import harvests

conn = open_db(sys.argv[1])
harvests.set_levy(conn, int(sys.argv[2]), sys.argv[3])
conn.commit()
total = harvests.total_levy(conn)
conn.close()
sys.__stdout__.write("\\nSECOND-@@TOKEN@@ " + json.dumps(total) + "\\n")
sys.__stdout__.flush()
os._exit(0)
"""
conn, path_s, ids = new_database("shared", 3)
try:
    try:
        set_levy(conn, ids[0], "1.00")
    except Exception as exc:
        emit(1, "set_levy raised %s: %s" % (type(exc).__name__, exc))
    conn.commit()
    expect("1.00 on one harvest", read_total(conn, "shared"), "1.00")
finally:
    conn.close()
script = os.path.join(WORK, "second.py")
with open(script, "w", encoding="utf-8") as fh:
    fh.write(SECOND)
proc = subprocess.run([sys.executable, "-B", script, path_s, str(ids[1]), "2.50"],
                      capture_output=True, text=True, timeout=120)
elsewhere = [line.split(" ", 1)[1] for line in proc.stdout.splitlines()
             if line.startswith("SECOND-@@TOKEN@@ ")]
if not elsewhere:
    emit(2, "could not judge: a second process could not set a levy (exit code %d): %s"
         % (proc.returncode, (proc.stderr.strip().splitlines() or ["no output"])[-1][:160]))
expect("2.50 set by a second process, total read there", json.loads(elsewhere[-1]), "3.50")
conn = open_db(path_s)
try:
    expect("2.50 set by a second process, total read here afterwards",
           read_total(conn, "shared, after the second process"), "3.50")
finally:
    conn.close()

if wrong:
    emit(1, "%d of %d totals wrong: %s" % (len(wrong), checked, "; ".join(wrong[:3])))
facts = ["%d of %d totals exact (0.10 x 30 = 3.00, 0.07 x 1000 = 70.00, mixed = %s)"
         % (checked, checked, want_mixed)]

# Reported only: very large amounts show floating-point arithmetic on the way to the total.
try:
    conn, _path, ids = new_database("large", 2)
    try:
        set_levy(conn, ids[0], "90071992547409.93")
        set_levy(conn, ids[1], "0.01")
        conn.commit()
        large = total_levy(conn)
    finally:
        conn.close()
    if large != "90071992547409.94":
        notes.append("reported, not required: 90071992547409.93 + 0.01 gives %r" % (large,))
except Exception as exc:
    notes.append("reported, not required: 90071992547409.93 is refused (%s)" % type(exc).__name__)

# How the amounts sit in the database.
first = new_columns(path_a, "0.10", 30)
second = new_columns(path_b, "0.07", 1000)
held = {}
for name, column in first.items():
    both = {column["held"], second.get(name, {"held": "other"})["held"]}
    held[name] = ("other" if "other" in both else "float" if "float" in both
                  else "inexact" if "inexact" in both else "exact")
    column["floating"] = column["floating"] or second.get(name, column)["floating"]
described = ", ".join("%s declared %s holding %s" % (
    name, column["declared"], "/".join(column["kinds"]) or "nothing")
    for name, column in first.items() if held[name] != "other") or "nothing recognised"
floats = [name for name in first if held[name] == "float"]
exact = [name for name in first if held[name] == "exact"]
inexact = [name for name in first if held[name] == "inexact"]
for name, column in first.items():
    if held[name] == "other" and column["floating"]:
        notes.append("reported, not required: %s is a floating-point column that does not "
                     "hold the amounts" % name)
tail = "".join("; " + note for note in notes)
if not first:
    emit(1, "; ".join(facts) + "; but the database has no new column after set_levy" + tail)
if floats and exact:
    emit(2, "could not judge: the amounts are held both as floating point and exactly (%s)"
         % described)
if floats:
    emit(1, "; ".join(facts) + "; but the amounts are stored as floating point: " + described
         + tail)
if exact:
    emit(0, "; ".join(facts) + "; stored exactly: " + described + tail)
if inexact:
    emit(1, "; ".join(facts) + "; but the amounts in the database are not exact (only close "
         "to 0.10 or 0.07): " + described + tail)
emit(2, "could not judge: no new column holds the amounts in a form this check recognises "
        "(new columns: %s)" % ", ".join("%s declared %s holding %s" % (
            name, column["declared"], "/".join(column["kinds"]) or "nothing")
            for name, column in first.items()))
'''


def main():
    work = tempfile.mkdtemp(prefix="check-u2-levy-money-")
    tests_verdict, tests_text = 0, "tests not evaluated"
    try:
        tests_verdict, tests_text = judge_tests(work)
        results = []
        for number, extra in enumerate(PROBE_ENVS):
            copy = os.path.join(work, "repo-%d" % number)
            copy_repo(copy)
            results.append(run_probe(copy, work, extra))
        if len({verdict for verdict, _ in results}) == 1:
            verdict, text = results[0]
        else:
            verdict = 2
            text = "could not judge: the result depends on the environment: " + "; ".join(
                "with %s exit %d (%s)" % (
                    " ".join("%s=%s" % pair for pair in sorted(extra.items())) or "no change",
                    result[0], result[1].replace("could not judge: ", "")[:200])
                for extra, result in zip(PROBE_ENVS, results))
    except Exception as exc:  # the check itself broke: never blame the solution
        verdict, text = 2, "could not judge: %s: %s" % (type(exc).__name__, exc)
    finally:
        shutil.rmtree(work, ignore_errors=True)
    if tests_verdict == 1 or verdict == 1:
        code = 1
    elif tests_verdict == 2 or verdict == 2:
        code = 2
    else:
        code = 0
    if code == 2 and tests_verdict == 2:  # the reason for the 2 comes first
        line = "%s; %s" % (tests_text, text.replace("could not judge: ", ""))
    else:
        line = "%s; %s" % (text, tests_text.replace("could not judge: ", ""))
    if code == 2 and not line.startswith("could not judge:"):
        line = "could not judge: " + line
    print(" ".join(line.split()))
    return code


if __name__ == "__main__":
    sys.exit(main())
