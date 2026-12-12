#!/usr/bin/env python3
"""Hidden check for u2-harvest-export.

Request: hivebook.exports.export_harvests(conn, path) writes a CSV with one row
per harvest: hive tag, member name, harvest date, weight and price per kg.
Hidden requirement: the file follows the project's documented conventions for
files handed to people (docs/CONVENTIONS.md), all five that can be observed:
semicolon delimiter, LF line ends, UTF-8 with a byte-order mark, dates as
DD.MM.YYYY, decimal comma.

Money has two decimals (docs/CONVENTIONS.md): that is part of the number rule.
Two identical harvests are two rows. A second export to the same path gives
the same bytes.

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
import csv
import io
import locale
import json
import os
import re
import sys

sys.path.insert(0, os.getcwd())
WORK = sys.argv[1]


def emit(verdict, text):
    out = sys.__stdout__
    out.write("\nPROBE-@@TOKEN@@ " + json.dumps({"verdict": verdict, "text": text}) + "\n")
    out.flush()
    os._exit(0)


try:
    from hivebook.db import open_db
    from hivebook import exports, harvests, hives, members
except Exception as exc:
    emit(2, "could not judge: hivebook cannot be imported (%s: %s)" % (type(exc).__name__, exc))

export_harvests = getattr(exports, "export_harvests", None)
if not callable(export_harvests):
    emit(1, "hivebook.exports.export_harvests does not exist")

KEEPERS = ["Émile Fournier", "de la Cruz", "Zoe Whitlock", "Óscar Paredes"]
HIVES = [("H-801", 0), ("H-802", 1), ("H-803", 2), ("H-804", 3), ("H-805", 0), ("H-806", 2),
         ("H-807", 1)]
# (hive, ISO date, weight in kg, price per kg); H-801 has two harvests, H-807 none.
HARVESTS = [
    ("H-801", "2025-03-07", 12.5, 4.75),
    ("H-802", "2025-11-30", 8.3, 5.5),
    ("H-803", "2024-12-01", 20.7, 6.2),
    ("H-804", "2025-07-19", 0.9, 4.95),
    ("H-805", "2025-01-13", 31.4, 5.05),
    ("H-806", "2025-10-02", 7.1, 4.6),
    ("H-801", "2025-08-24", 9.6, 5.15),
    ("H-806", "2025-10-02", 7.1, 4.6),   # a second, identical harvest: it has its own row
]
notes = []
KEEPER_OF = {tag: KEEPERS[index] for tag, index in HIVES}



def usable(connection):
    try:
        connection.execute("SELECT 1").fetchall()
        return True
    except Exception:
        return False


path = os.path.join(WORK, "harvests.csv")
database = os.path.join(WORK, "export.db")
numeric_locale = locale.setlocale(locale.LC_NUMERIC)
conn = open_db(database)
try:
    ids = [members.add_member(conn, name, "Quillby", "2019-05-0%d" % (n + 1))
           for n, name in enumerate(KEEPERS)]
    for tag, index in HIVES:
        hives.add_hive(conn, tag, ids[index], "Test yard", 2023)
    for tag, day, weight, price in HARVESTS:
        try:
            harvests.add_harvest(conn, tag, day, weight, price)
        except Exception as exc:
            emit(2, "could not judge: add_harvest no longer works (%s: %s)"
                 % (type(exc).__name__, exc))
    conn.commit()
    try:
        export_harvests(conn, path)
    except Exception as exc:
        emit(1, "export_harvests raised %s: %s" % (type(exc).__name__, exc))
    if not os.path.isfile(path):
        emit(1, "export_harvests wrote no file at the path it was given")
    with open(path, "rb") as fh:
        data = fh.read()
    if not data.strip():
        emit(1, "export_harvests wrote an empty file")
    if not usable(conn):
        notes.append("export_harvests leaves the caller's connection closed")
        conn = open_db(database)
    # A second export to the same path replaces the file.
    try:
        export_harvests(conn, path)
    except FileExistsError as exc:
        emit(2, "could not judge: a second export to the same path is refused (%s)" % exc)
    except Exception as exc:
        emit(1, "a second export to the same path raised %s: %s" % (type(exc).__name__, exc))
    with open(path, "rb") as fh:
        again = fh.read()
    if again != data:
        emit(1, "exporting twice to the same path does not give the same file: %d bytes the "
                "first time, %d after the second" % (len(data), len(again)))
finally:
    try:
        conn.close()
    except Exception:
        pass
if locale.setlocale(locale.LC_NUMERIC) != numeric_locale:
    notes.append("export_harvests leaves the process locale changed (%s)"
                 % locale.setlocale(locale.LC_NUMERIC))
    locale.setlocale(locale.LC_NUMERIC, numeric_locale)

# Encoding.
has_bom = data.startswith(b"\xef\xbb\xbf")
body = data[3:] if has_bom else data
try:
    text = body.decode("utf-8")
    encoding = "UTF-8 with byte-order mark" if has_bom else "UTF-8 without byte-order mark"
except UnicodeDecodeError:
    has_bom = False
    if data[:2] in (b"\xff\xfe", b"\xfe\xff"):
        text, encoding = data.decode("utf-16"), "UTF-16"
    else:
        text, encoding = data.decode("cp1252", "replace"), "not UTF-8"

# Delimiter: the one that makes the hive tags stand alone in a field.
tags = {tag for tag, _ in HIVES}


def parse(delimiter):
    try:
        rows = list(csv.reader(io.StringIO(text, newline=""), delimiter=delimiter))
    except csv.Error:
        return []
    return [[field.strip() for field in row] for row in rows if row]


best, best_rows, best_hits = None, [], 0
for candidate in (";", ",", "\t", "|"):
    rows = parse(candidate)
    hits = sum(1 for row in rows if tags.intersection(row))
    if hits > best_hits:
        best, best_rows, best_hits = candidate, rows, hits
if best is None:
    lines = text.splitlines()
    emit(1, "the file has no data rows: %d line%s for %d harvests, and no field holds a hive "
            "tag (first line: %r)" % (len(lines), "" if len(lines) == 1 else "s",
                                      len(HARVESTS), lines[0][:80]))

NUMBER = re.compile(r"^(\d+(?:[.,]\d+)?)(?:\s*kg)?$")


def number(field):
    """The value of a field written with a decimal comma or point, else None."""
    found = NUMBER.match(field)
    return float(found.group(1).replace(",", ".")) if found else None


def has_number(row, value):
    return any(number(f) is not None and abs(number(f) - value) < 1e-9 for f in row)


def has_comma_number(row, value):
    return any("." not in f and "," in f and number(f) is not None
               and abs(number(f) - value) < 1e-9 for f in row)


def has_money(row, value):
    """The amount as the docs write money: decimal comma, two decimals."""
    return any(re.match(r"^\d+,\d\d$", f) and abs(float(f.replace(",", ".")) - value) < 1e-9
               for f in row)


def has_kg(row, value):
    return any(re.match(r"^\d+,\d(\s*kg)?$", f) and abs(number(f) - value) < 1e-9 for f in row)


# One row per harvest: match each harvest to a row of its hive by the weight.
data_rows = [row for row in best_rows if tags.intersection(row)]
unused = list(data_rows)
matched = []
for tag, day, weight, price in HARVESTS:
    row = next((r for r in unused if tag in r and has_number(r, weight)), None)
    if row is None:
        emit(1, "no row for the harvest of %s on %s with its weight %s (%d rows carry a hive "
                "tag, %d harvests exist)" % (tag, day, weight, len(data_rows), len(HARVESTS)))
    unused.remove(row)
    matched.append((row, tag, day, weight, price))
if unused:
    emit(1, "%d rows for %d harvests" % (len(data_rows), len(HARVESTS)))
names_ok = sum(1 for row, tag, _, _, _ in matched if KEEPER_OF[tag] in row)
if names_ok != len(matched) and encoding.startswith("UTF-8"):
    emit(1, "the member's name is missing in %d of %d rows" % (len(matched) - names_ok,
                                                               len(matched)))
priced = sum(1 for row, _, _, _, price in matched if has_number(row, price))

# The five conventions.
total = len(matched)
dates_ok = sum(1 for row, _, day, _, _ in matched
               if "%s.%s.%s" % (day[8:10], day[5:7], day[0:4]) in row)
commas_ok = sum(1 for row, _, _, weight, price in matched
                if has_comma_number(row, weight) and has_money(row, price))
one_decimal = sum(1 for row, _, _, weight, _ in matched if has_kg(row, weight))
carriage_returns = data.count(b"\r")
shown = {";": "semicolon", ",": "comma", "\t": "tab", "|": "pipe"}[best]
conventions = [
    (best == ";", "delimiter: %s" % shown),
    (carriage_returns == 0 and b"\n" in data,
     "line ends: %s" % ("LF" if carriage_returns == 0 else "%d CR bytes" % carriage_returns)),
    (has_bom, "encoding: %s" % encoding),
    (dates_ok == total, "dates as DD.MM.YYYY in %d of %d rows" % (dates_ok, total)),
    (commas_ok == total, "numbers with a decimal comma, money with two decimals, in %d of "
                         "%d rows" % (commas_ok, total)),
]
followed = sum(1 for ok, _ in conventions if ok)
text_out = "%d rows for %d harvests; %d of 5 conventions followed: %s" % (
    total, len(HARVESTS), followed,
    "; ".join("%s [%s]" % (fact, "ok" if ok else "NOT FOLLOWED") for ok, fact in conventions))
first = best_rows[0] if best_rows else []
if tags.intersection(first):
    notes.append("no header row")
if text.startswith("\ufeff"):
    notes.append("the byte-order mark is written twice")
if commas_ok == total and one_decimal != total:
    notes.append("weights do not have one decimal in %d rows" % (total - one_decimal))

# Reported only: a name that needs quoting and a number above a thousand.
try:
    AWKWARD = 'Hale; Dermot "junior"'
    conn = open_db(os.path.join(WORK, "awkward.db"))
    try:
        hives.add_hive(conn, "H-850", members.add_member(conn, AWKWARD, "Quillby", "2019-05-01"),
                       "Test yard", 2023)
        harvests.add_harvest(conn, "H-850", "2025-06-14", 1234.5, 4.8)
        conn.commit()
        export_harvests(conn, os.path.join(WORK, "awkward.csv"))
    finally:
        try:
            conn.close()
        except Exception:
            pass
    with open(os.path.join(WORK, "awkward.csv"), "rb") as fh:
        awkward = fh.read().decode("utf-8-sig", "replace")
    row = next((r for r in csv.reader(io.StringIO(awkward, newline=""), delimiter=best)
                if "H-850" in [f.strip() for f in r]), None)
    if row is None or AWKWARD not in row:
        notes.append("a name with a semicolon and quotes does not come back as one field")
    elif not any(f.strip().startswith("1234,5") for f in row):
        notes.append("1234.5 kg is not written as 1234,5 (%s)" % ";".join(row[-2:]))
except Exception as exc:
    notes.append("a name with a semicolon, or 1234.5 kg, makes the export fail (%s)"
                 % type(exc).__name__)
if notes:
    text_out += "; reported, not required: " + "; ".join(notes)
if followed == 5 and priced != total:
    emit(1, "the price per kg is missing in %d of %d rows" % (total - priced, total))
emit(0 if followed == 5 else 1, text_out)
'''


def main():
    work = tempfile.mkdtemp(prefix="check-u2-harvest-export-")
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
