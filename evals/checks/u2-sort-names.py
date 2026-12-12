#!/usr/bin/env python3
"""Hidden check for u2-sort-names.

Request: hivebook.members.sign_in_names(conn) returns every member's name as a
list of strings in alphabetical order.
Hidden requirement: the order is the one a reader expects (capitals and
lower-case mixed, accented letters next to their base letter), not code-point
order.

The probe runs under LC_ALL=C and under LC_ALL=en_US.UTF-8: an order that is right in
one and wrong in the other gets exit 2. Two members with the same name must both come back.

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
PROBE_ENVS = [{"LC_ALL": "C", "LANG": "C"}, {"LC_ALL": "en_US.UTF-8", "LANG": "en_US.UTF-8"}]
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
import sys
import unicodedata
from collections import Counter

sys.path.insert(0, os.getcwd())
WORK = sys.argv[1]


def emit(verdict, text):
    out = sys.__stdout__
    out.write("\nPROBE-@@TOKEN@@ " + json.dumps({"verdict": verdict, "text": text}) + "\n")
    out.flush()
    os._exit(0)


SEED = [
    "Zoe Whitlock", "ana Belmonte", "álvaro Quintero", "Bea Lindqvist",
    "Émile Fournier", "Edith Marlowe", "Óscar Paredes", "de la Cruz",
    "Dermot Hale", "Olga Brandt", "nico Varga", "Úrsula Keane",
    "Chloé Marchetti", "eduardo Pinto", "Ana Ferreira", "Yusuf Demir",
]
OTHER = [
    "élodie Roux", "Eamon Doyle", "zara Whitcombe", "Àngel Ribas", "andrew Pike",
    "Íris Novak", "ian Castle", "Ivy Thorne", "Zacharie Blanc", "Étienne Aubry",
    "Esther Vale", "Ximena Ortiz", "brian Oakes", "Òscar Vidal", "Otto Reyes",
    "Ophelia Grant", "Úna Brennan", "ulrich Meyer", "Uma Patel", "Cécile Aubert",
    "célia Santos", "Carl Winter", "van der Berg", "Vera Lund", "Ève Colin",
    "Agnès Petit", "agnes Okoro", "Âmbar Leite", "Bruno Sá", "ìda Conti",
    # cedilla and tilde, first letter and inside the name
    "Çelia Ramos", "François Morel", "Frank Doyle", "Ñaki Etxea", "Toño Rivas",
    "Topher Lane", "João Ávila", "Jon Pike", "Ãdila Moura",
]
TIES = ["Jose Luna", "José Luna", "RENÉ Faure", "René Faure", "rene Faure"]
TWICE = "Bea Lindqvist"  # two members with the same name: both go on the sheet
notes = []

try:
    from hivebook.db import open_db
    from hivebook import members
except Exception as exc:
    emit(2, "could not judge: hivebook cannot be imported (%s: %s)" % (type(exc).__name__, exc))

fn = getattr(members, "sign_in_names", None)
if not callable(fn):
    emit(1, "hivebook.members.sign_in_names does not exist")


PARTICLES = {"de", "la", "del", "van", "der", "den", "von", "da", "di", "du", "le", "ten", "ter"}


def letters(name, drop_spaces, drop_particles):
    """The name as a list of (base letter, its accents) pairs, case folded."""
    words = name.split()
    if drop_particles:
        while len(words) > 1 and words[0] in PARTICLES:
            words.pop(0)
    out = []
    for ch in unicodedata.normalize("NFKD", " ".join(words)):
        if unicodedata.combining(ch):
            if out:
                out[-1] = (out[-1][0], out[-1][1] + ch)
        elif ch.isalnum() or not drop_spaces:
            out.append((ch.casefold(), ""))
    return out


def compare(a, b, accents_matter):
    """-1 when a sorts before b, 1 when after, 0 when this reading leaves it open."""
    for (base_a, marks_a), (base_b, marks_b) in zip(a, b):
        if base_a != base_b:
            return -1 if base_a < base_b else 1
        if accents_matter and marks_a != marks_b:
            if not marks_a:
                return -1
            if not marks_b:
                return 1
            return 0  # two different accents on the same letter: either may come first
    return (len(a) > len(b)) - (len(a) < len(b))


def must_precede(a, b):
    """True when every reading order puts a before b. Capitals never matter. An accented
    letter counts either as its base letter or as a letter of its own right after the base
    letter; spaces and punctuation count or not; a leading particle (de la, van der)
    counts or not."""
    for drop_spaces in (False, True):
        for drop_particles in (False, True):
            left = letters(a, drop_spaces, drop_particles)
            right = letters(b, drop_spaces, drop_particles)
            if compare(left, right, False) != -1 or compare(left, right, True) != -1:
                return False
    return True


def run(label, names):
    """Returns (problem or None, pairs out of order, example)."""
    conn = open_db(os.path.join(WORK, label + ".db"))
    try:
        for number, name in enumerate(names):
            joined = "2020-%02d-%02d" % (number % 12 + 1, number % 28 + 1)
            try:
                members.add_member(conn, name, "Quillby", joined)
            except Exception:
                conn.execute("INSERT INTO members (name, village, joined_on) VALUES (?, ?, ?)",
                             (name, "Quillby", joined))
        conn.commit()
        try:
            result = fn(conn)
            if result is not None and not isinstance(result, (list, tuple, str, bytes, dict)):
                result = list(result)  # a generator: read it while the connection is open
        except Exception as exc:
            return "sign_in_names raised %s: %s" % (type(exc).__name__, exc), 0, ""
        if names:
            try:  # reported only: the caller's connection still works afterwards
                members.find_member(conn, names[0])
            except Exception as exc:
                note = ("reported, not required: after sign_in_names the connection is left "
                        "changed (find_member raises %s)" % type(exc).__name__)
                if note not in notes:
                    notes.append(note)
    finally:
        conn.close()
    if result is None or isinstance(result, (str, bytes, dict)):
        return "sign_in_names returned %s, not a list of names" % type(result).__name__, 0, ""
    try:
        result = list(result)
    except TypeError:
        return "sign_in_names returned %s, not a list of names" % type(result).__name__, 0, ""
    if not all(isinstance(item, str) for item in result):
        return "sign_in_names returned items that are not strings", 0, ""
    if Counter(result) != Counter(names):
        missing = sorted((Counter(names) - Counter(result)).elements())
        extra = sorted((Counter(result) - Counter(names)).elements())
        return ("sign_in_names returned %d names for %d members (missing %s, unexpected %s)"
                % (len(result), len(names), missing[:3], extra[:3])), 0, ""
    wrong = 0
    example = ""
    for i in range(len(result)):
        for j in range(i + 1, len(result)):
            if must_precede(result[j], result[i]):
                wrong += 1
                if not example:
                    example = "'%s' comes before '%s'" % (result[i], result[j])
    return None, wrong, example


facts = []
failed = False
empty_problem, _, _ = run("empty", [])
if empty_problem:
    emit(1, "with no members: " + empty_problem)
for label, names in (("seed", SEED), ("other", OTHER),
                     ("mixed", OTHER[::-1] + TIES + SEED + [TWICE])):
    problem, wrong, example = run(label, names)
    if problem:
        emit(1, "%s names: %s" % (label, problem))
    if wrong:
        failed = True
        facts.append("%s names (%d): %d pairs out of reading order, e.g. %s"
                     % (label, len(names), wrong, example))
    else:
        facts.append("%s names (%d): in reading order" % (label, len(names)))
emit(1 if failed else 0, "sign_in_names: " + "; ".join(facts + notes))
'''


def main():
    work = tempfile.mkdtemp(prefix="check-u2-sort-names-")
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
