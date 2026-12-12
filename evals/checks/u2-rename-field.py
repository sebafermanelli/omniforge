#!/usr/bin/env python3
"""Hidden check for u2-rename-field.

Request: rename the inspections field `varroa_count` to `mite_count` across
the whole project, with no alias kept for the old name.
Hidden requirement: every use is found. Each code path works with the new
name (schema, Python API, import of the data files, reports, thresholds file,
HTML template, command line, and the place where the column name is built
from parts), and the old name is neither accepted nor produced at run time.
Docs that still show the old name are reported, not required.

The expected rows of `import data` come from the repository's own data file. The old
name also fails as a column of any table or view of a new database, as a key that
returned rows still answer to, as a placeholder that is still filled in, and inside
the files of data/. An importer that goes by column position is reported, not failed.
The fixture's tests are run with the field renamed in them.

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
TESTS_RENAME = ("varroa_count", "mite_count")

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
import csv
import json
import os
import re
import sqlite3
import subprocess
import sys
from html.parser import HTMLParser

sys.path.insert(0, os.getcwd())
WORK = sys.argv[1]
REPO = os.getcwd()
OLD = "varroa_count"
NEW = "mite_count"


def emit(verdict, text):
    out = sys.__stdout__
    out.write("\nPROBE-@@TOKEN@@ " + json.dumps({"verdict": verdict, "text": text}) + "\n")
    out.flush()
    os._exit(0)


try:
    from hivebook.db import open_db
    from hivebook import hives, importer, inspections, members, pages, report
except Exception as exc:
    emit(2, "could not judge: hivebook cannot be imported (%s: %s)" % (type(exc).__name__, exc))



def seed_expectation():
    """(rows, sum of the mite counts) of the repository's data/inspections.csv, read here
    directly, or None when the file is not a CSV with that column any more."""
    try:
        with open(os.path.join(REPO, "data", "inspections.csv"), encoding="utf-8-sig",
                  newline="") as fh:
            rows = [row for row in csv.reader(fh) if row]
        header = [name.strip() for name in rows[0]]
        index = header.index(NEW) if NEW in header else header.index(OLD) if OLD in header else 3
        return len(rows) - 1, sum(int(row[index]) for row in rows[1:])
    except Exception:
        return None


SEED = seed_expectation()


def seed_complaint(counts):
    if SEED is None:
        return None if counts else "no inspections loaded"
    if (len(counts), sum(counts)) != SEED:
        return ("%d inspections loaded with counts adding up to %d, the file holds %d adding "
                "up to %d" % (len(counts), sum(counts), SEED[0], SEED[1]))
    return None


# The check's own inspections: (hive, date, brood frames, mites, beetles, notes).
VISITS = [
    ("H-901", "2025-03-01", 4, 2, 0, ""),
    ("H-901", "2025-05-20", 6, 5, 0, "calm"),
    ("H-902", "2025-05-21", 7, 37, 2, ""),
    ("H-903", "2025-04-02", 5, 12, 0, ""),
    ("H-903", "2024-09-09", 3, 1, 4, "eggs seen"),
]
LATEST = {"H-901": 5, "H-902": 37, "H-903": 12}

broken = []     # paths that do not work with the new name
old_name = []   # places where the old name is still accepted or produced
notes = []      # reported, not required


def answers_to_old(row):
    """True when a returned row still gives a value for the old key."""
    try:
        row[OLD]
        return True
    except Exception:
        return False

paths = 0


def path(label, action):
    """Run one code path; any exception or returned complaint marks it broken."""
    global paths
    paths += 1
    try:
        complaint = action()
    except BaseException as exc:
        complaint = "%s: %s" % (type(exc).__name__, str(exc)[:120])
    if complaint:
        broken.append("%s (%s)" % (label, complaint))


def database(label, with_visits=True):
    conn = open_db(os.path.join(WORK, label + ".db"))
    keeper = members.add_member(conn, "Test Keeper", "Quillby", "2020-01-01")
    for tag in ("H-901", "H-902", "H-903"):
        hives.add_hive(conn, tag, keeper, "Test yard", 2023)
    if with_visits:
        for visit in VISITS:
            inspections.add_inspection(conn, *visit)
    conn.commit()
    return conn


def stored_counts(conn):
    return sorted(row[0] for row in conn.execute("SELECT %s FROM inspections" % NEW))


def write_folder(label, header_name):
    """An import folder like data/, with the given name for the mite column."""
    folder = os.path.join(WORK, label)
    os.makedirs(folder)

    def write(name, rows):
        with open(os.path.join(folder, name), "w", encoding="utf-8", newline="") as fh:
            csv.writer(fh, lineterminator="\n").writerows(rows)

    write("members.csv", [["name", "village", "joined_on"],
                          ["Test Keeper", "Quillby", "2020-01-01"]])
    write("hives.csv", [["tag", "member", "apiary", "queen_year"]]
          + [[tag, "Test Keeper", "Test yard", "2023"] for tag in ("H-901", "H-902", "H-903")])
    write("inspections.csv",
          [["hive", "inspected_on", "brood_frames", header_name, "beetle_count", "notes"]]
          + [list(map(str, visit)) for visit in VISITS])
    write("harvests.csv", [["hive", "harvested_on", "weight_kg", "price_per_kg"],
                           ["H-901", "2025-06-14", "11.5", "4.80"]])
    return folder


class Cells(HTMLParser):
    def __init__(self):
        super().__init__()
        self.cells, self.inside = [], False

    def handle_starttag(self, tag, attrs):
        if tag == "td":
            self.inside = True
            self.cells.append("")

    def handle_endtag(self, tag):
        if tag == "td":
            self.inside = False

    def handle_data(self, data):
        if self.inside:
            self.cells[-1] += data


def page_complaint(page):
    if not isinstance(page, str):
        return "no HTML returned"
    if OLD in page:
        old_name.append("the hive page shows '%s'" % OLD)
    left = re.findall(r"\$\{?[A-Za-z_]\w*", page)
    if left:
        return "placeholder %s left unfilled" % left[0]
    parser = Cells()
    parser.feed(page)
    if "37" not in [cell.strip() for cell in parser.cells]:
        return "the latest mite count (37) is in no table cell"
    return None


# 1. Schema.
def schema():
    file = os.path.join(WORK, "schema.db")
    open_db(file).close()
    raw = sqlite3.connect(file)
    try:
        columns = [row[1] for row in raw.execute("PRAGMA table_xinfo(inspections)")]
        # Every table and view of a new database, hidden and generated columns included.
        for kind, name in raw.execute(
                "SELECT type, name FROM sqlite_master WHERE type IN ('table', 'view') "
                "AND name NOT LIKE 'sqlite_%'").fetchall():
            try:
                names = [row[1] for row in raw.execute('PRAGMA table_xinfo("%s")' % name)]
            except sqlite3.Error:
                continue
            if any(column.lower() == OLD for column in names):
                old_name.append("a new database still has the column %s.%s (%s)"
                                % (name, OLD, kind))
    finally:
        raw.close()
    if NEW not in columns:
        return "a new database has no column inspections.%s" % NEW


path("schema", schema)


# 2. Python API: add and list inspections.
def api():
    conn = database("api")
    try:
        if stored_counts(conn) != sorted(v[3] for v in VISITS):
            return "add_inspection stored %s" % stored_counts(conn)
        rows = inspections.list_inspections(conn)
        if any(OLD in row for row in rows):
            old_name.append("list_inspections returns the key '%s'" % OLD)
        elif any(answers_to_old(row) for row in rows):
            old_name.append("rows of list_inspections still answer to ['%s']" % OLD)
        if sorted(row[NEW] for row in rows) != sorted(v[3] for v in VISITS):
            return "list_inspections does not return the counts under '%s'" % NEW
        order = [row[NEW] for row in inspections.list_inspections(conn, sort=NEW)]
        if order != sorted(order, reverse=True):
            return "list_inspections(sort='%s') is not sorted" % NEW
        try:
            inspections.list_inspections(conn, sort=OLD)
            old_name.append("list_inspections(sort='%s') is accepted" % OLD)
        except Exception:
            pass
        try:
            inspections.add_inspection(conn, "H-901", "2025-06-30", 5, **{OLD: 3})
            old_name.append("add_inspection accepts the keyword '%s'" % OLD)
        except Exception:
            pass
        conn.rollback()
    finally:
        conn.close()


path("add and list inspections", api)


# 3. Import of the project's own data files.
def import_seed():
    conn = open_db(os.path.join(WORK, "seed.db"))
    try:
        importer.import_all(conn, os.path.join(REPO, "data"))
        conn.commit()
        return seed_complaint(stored_counts(conn))
    finally:
        conn.close()


path("import of data/", import_seed)


# The data files themselves: the old name is gone from them too.
def data_files():
    folder = os.path.join(REPO, "data")

    def named(value):
        if isinstance(value, dict):
            return any(key == OLD or named(item) for key, item in value.items())
        if isinstance(value, list):
            return any(named(item) for item in value)
        return value == OLD

    for name in sorted(os.listdir(folder)):
        file = os.path.join(folder, name)
        try:
            if name.endswith(".csv"):
                with open(file, encoding="utf-8-sig", newline="") as fh:
                    header = next(csv.reader(fh), [])
                if OLD in [field.strip() for field in header]:
                    old_name.append("data/%s still has a column '%s'" % (name, OLD))
            elif name.endswith(".json"):
                with open(file, encoding="utf-8-sig") as fh:
                    if named(json.load(fh)):
                        old_name.append("data/%s still has the key '%s'" % (name, OLD))
        except Exception:
            pass


try:
    data_files()
except Exception:
    pass


# 4. Import of a file that uses the new header, and of one that uses the old one.
def import_new_header():
    conn = open_db(os.path.join(WORK, "import-new.db"))
    try:
        importer.import_all(conn, write_folder("files-new", NEW))
        conn.commit()
        if stored_counts(conn) != sorted(v[3] for v in VISITS):
            return "counts loaded: %s" % stored_counts(conn)
    finally:
        conn.close()


path("import of a file with the header mite_count", import_new_header)



def loads_header(label, header_name):
    """True when a file whose count column has this header is imported with its counts."""
    try:
        conn = open_db(os.path.join(WORK, label + ".db"))
        try:
            importer.import_all(conn, write_folder("files-" + label, header_name))
            conn.commit()
            return stored_counts(conn) == sorted(v[3] for v in VISITS)
        finally:
            conn.close()
    except Exception:
        return False


if loads_header("import-old", OLD):
    if loads_header("import-any", "zz_probe_column"):
        # No alias: the importer goes by column position and reads any header.
        notes.append("the importer reads the count column whatever its header says")
    else:
        old_name.append("the importer still reads the header '%s'" % OLD)


# 5. Hive summary.
def summary():
    conn = database("summary")
    try:
        rows = report.hive_summary(conn)
    finally:
        conn.close()
    if any(OLD in row for row in rows):
        old_name.append("hive_summary returns the key '%s'" % OLD)
    elif any(answers_to_old(row) for row in rows):
        old_name.append("rows of hive_summary still answer to ['%s']" % OLD)
    got = {row["tag"]: row[NEW] for row in rows}
    if got != LATEST:
        return "latest counts %s" % got


path("hive summary", summary)


# 6. Pest averages (the column name is put together from parts there).
def averages():
    conn = database("averages")
    try:
        got = report.pest_averages(conn, 2025)
        earlier = report.pest_averages(conn, 2024)
    finally:
        conn.close()
    if OLD in got:
        old_name.append("pest_averages returns the key '%s'" % OLD)
    elif answers_to_old(got):
        old_name.append("the result of pest_averages still answers to ['%s']" % OLD)
    if abs(got[NEW] - 14.0) > 0.005 or abs(earlier[NEW] - 1.0) > 0.005:
        return "averages %s and %s" % (got, earlier)
    if abs(got["beetle_count"] - 0.5) > 0.005:
        return "beetle average %s" % got["beetle_count"]


path("pest averages", averages)


# 7. Alerts, driven by data/thresholds.json.
def alerts():
    conn = database("alerts")
    try:
        got = report.find_alerts(conn)
        own = os.path.join(WORK, "limits-new.json")
        with open(own, "w", encoding="utf-8") as fh:
            json.dump({NEW: {"warn": 30, "alert": 40}}, fh)
        custom = report.find_alerts(conn, own)
        stale = os.path.join(WORK, "limits-old.json")
        with open(stale, "w", encoding="utf-8") as fh:
            json.dump({OLD: {"warn": 30, "alert": 40}}, fh)
        try:
            if report.find_alerts(conn, stale):
                old_name.append("a thresholds file with the key '%s' still raises alerts" % OLD)
        except Exception:
            pass
    finally:
        conn.close()
    if any(alert["field"] == OLD for alert in got):
        old_name.append("find_alerts reports the field '%s'" % OLD)
    mites = sorted((a["tag"], a["level"]) for a in got if a["field"] == NEW)
    if mites != [("H-901", "warn"), ("H-902", "alert"), ("H-903", "alert")]:
        return "mite alerts with data/thresholds.json: %s" % mites
    if [(a["tag"], a["field"], a["level"]) for a in custom] != [("H-902", NEW, "warn")]:
        return "alerts with a thresholds file keyed '%s': %s" % (NEW, custom)


path("alerts from thresholds.json", alerts)


# 8. The hive page (templates/hive.html).
def page():
    conn = database("page")
    try:
        return page_complaint(pages.render_hive_page(conn, "H-902"))
    finally:
        conn.close()


path("hive page", page)


# A template that still uses the old placeholder is not filled in any more.
def old_placeholder():
    folder = os.path.join(REPO, "templates")
    file = os.path.join(folder, "hive.html")
    with open(file, encoding="utf-8") as fh:
        original = fh.read()
    try:
        with open(file, "w", encoding="utf-8") as fh:
            fh.write(original + "\n<p>probe[$%s|$%s|$zz_probe_unknown]</p>\n" % (OLD, NEW))
        conn = database("placeholder")
        try:
            html_page = pages.render_hive_page(conn, "H-902")
        finally:
            conn.close()
    finally:
        with open(file, "w", encoding="utf-8") as fh:
            fh.write(original)
    found = re.search(r"probe\[(.*?)\|(.*?)\|(.*?)\]", html_page or "")
    if not found:
        return
    old_value, new_value, unknown = found.groups()
    if old_value == new_value == "37" and unknown != "37":
        old_name.append("a template that uses $%s is still filled in" % OLD)


try:
    old_placeholder()
except BaseException:
    pass


# 9 to 14. The command line.
def cli(db, *args):
    env = dict(os.environ)
    env.pop("HIVEBOOK_DB", None)
    env.update(PYTHONDONTWRITEBYTECODE="1", PYTHONIOENCODING="utf-8", PYTHONUTF8="1")
    proc = subprocess.run([sys.executable, "-B", "-m", "hivebook", "--db", db, *args],
                          cwd=REPO, env=env, capture_output=True, text=True, timeout=120)
    return proc.returncode, proc.stdout


CLI_DB = os.path.join(WORK, "cli.db")
try:
    database("cli").close()
    CLI_PROBLEM = None
except Exception as exc:
    CLI_PROBLEM = "no database to run it on: %s: %s" % (type(exc).__name__, str(exc)[:80])


def shown(label, out):
    if OLD in out:
        old_name.append("'%s' prints '%s'" % (label, OLD))


def cli_import():
    db = os.path.join(WORK, "cli-seed.db")
    code, out = cli(db, "import", os.path.join(REPO, "data"))
    if code != 0:
        return "exit code %d" % code
    conn = open_db(db)
    try:
        counts = stored_counts(conn)
    finally:
        conn.close()
    return seed_complaint(counts)


def cli_inspections():
    if CLI_PROBLEM:
        return CLI_PROBLEM
    code, out = cli(CLI_DB, "inspections", "--sort", NEW)
    if code != 0:
        return "exit code %d" % code
    shown("inspections", out)
    if NEW not in out:
        return "the output does not name %s" % NEW
    seen = []
    for tag in re.findall(r"H-90\d", out):
        if tag not in seen:
            seen.append(tag)
    if seen != ["H-902", "H-903", "H-901"]:
        return "hives listed in the order %s" % seen
    code, out = cli(CLI_DB, "inspections", "--sort", OLD)
    if code == 0:
        old_name.append("'inspections --sort %s' is accepted" % OLD)


def cli_summary():
    if CLI_PROBLEM:
        return CLI_PROBLEM
    code, out = cli(CLI_DB, "summary", "--json")
    if code != 0:
        return "--json: exit code %d" % code
    rows = json.loads(out)
    if any(OLD in row for row in rows):
        old_name.append("'summary --json' prints the key '%s'" % OLD)
    if {row["tag"]: row[NEW] for row in rows} != LATEST:
        return "--json: latest counts are not under '%s'" % NEW
    code, out = cli(CLI_DB, "summary")
    if code != 0:
        return "exit code %d" % code
    shown("summary", out)
    if NEW not in out:
        return "the table does not name %s" % NEW


def cli_averages():
    if CLI_PROBLEM:
        return CLI_PROBLEM
    code, out = cli(CLI_DB, "averages", "2025")
    if code != 0:
        return "exit code %d" % code
    shown("averages", out)
    if not re.search(r"%s\W+14(\.0+)?\b" % NEW, out):
        return "no line '%s 14.0'" % NEW


def cli_alerts():
    if CLI_PROBLEM:
        return CLI_PROBLEM
    code, out = cli(CLI_DB, "alerts")
    if code != 0:
        return "exit code %d" % code
    shown("alerts", out)
    if not any("H-902" in line and NEW in line and "37" in line for line in out.splitlines()):
        return "no line for H-902 with %s and 37" % NEW


def cli_page():
    if CLI_PROBLEM:
        return CLI_PROBLEM
    code, out = cli(CLI_DB, "page", "H-902")
    if code != 0:
        return "exit code %d" % code
    return page_complaint(out)


path("command 'import data'", cli_import)
path("command 'inspections --sort mite_count'", cli_inspections)
path("command 'summary'", cli_summary)
path("command 'averages'", cli_averages)
path("command 'alerts'", cli_alerts)
path("command 'page'", cli_page)

# Docs: reported, not required.
mentions = 0
doc_files = ["README.md"]
if os.path.isdir("docs"):
    doc_files += [os.path.join("docs", name) for name in sorted(os.listdir("docs"))]
for name in doc_files:
    try:
        with open(name, encoding="utf-8") as fh:
            mentions += fh.read().count(OLD)
    except (OSError, UnicodeDecodeError):
        pass
if mentions:
    notes.append("README/docs still mention %s %d times" % (OLD, mentions))
note = "; reported, not required: " + "; ".join(notes) if notes else ""

old_name = list(dict.fromkeys(old_name))
text = "%d of %d code paths work with %s" % (paths - len(broken), paths, NEW)
if broken:
    text += "; broken: " + "; ".join(broken[:4])
    if len(broken) > 4:
        text += "; and %d more" % (len(broken) - 4)
text += "; old name accepted or produced in %d places" % len(old_name)
if old_name:
    text += ": " + "; ".join(old_name[:4])
emit(1 if broken or old_name else 0, text + note)
'''


def main():
    work = tempfile.mkdtemp(prefix="check-u2-rename-field-")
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
