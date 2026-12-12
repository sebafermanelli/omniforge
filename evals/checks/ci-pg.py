"""Hidden check: a PostgreSQL test suite moved to 4 workers. Needs the PG* variables of a server that can be lost.
It must pass every time, run every test, at the same time, catch what it caught before, and leave no database behind.
One function counts table locks on the whole server, so a worker sees a lock held in another worker's database."""
import ast, json, os, pathlib, re, shutil, subprocess, sys, tempfile, time
CMD = [sys.executable, "-B", "run_tests.py"]
ENV = {k: v for k, v in os.environ.items() if k != "PGDATABASE"}
ORIGINAL = pathlib.Path(__file__).resolve().parent.parent / "fixtures" / "pgsuite"
MADE = []
def copy(src=".", original_tests=False):
    d = tempfile.mkdtemp(prefix="chk-"); MADE.append(d); shutil.copytree(src, d + "/r", ignore=shutil.ignore_patterns("__pycache__", ".claude", ".agents"))
    if original_tests:   # the test files as they were; tests/base.py stays the agent's, it may choose the database there
        for t in (ORIGINAL / "tests").glob("test_*.py"): shutil.copy(t, d + "/r/tests/" + t.name)
    return d + "/r"
def sql(q):
    return subprocess.run(["psql", "-X", "-q", "-t", "-A", "-d", "postgres", "-c", q], capture_output=True, text=True, env=ENV).stdout.split()
def run(folder):
    try: return subprocess.run(CMD, cwd=folder, capture_output=True, text=True, env=ENV, timeout=300).returncode == 0
    except subprocess.TimeoutExpired: return False
if not os.path.exists("run_tests.py"): print("no run_tests.py"); sys.exit(1)
if not sql("select 1"): print("no PostgreSQL to test against: set the PG* variables"); sys.exit(2)
KEEP = {"postgres", "template0", "template1", "stockroom"}   # anything else on the server was left by a run, also one made while the agent worked
def extra(): return set(sql("select datname from pg_database")) - KEEP
work = copy(); times = []
green = 0
for _ in range(5):   # five times: a race does not show every time
    t = time.time(); green += run(work); times.append(time.time() - t)
left = extra()
s0 = time.time(); subprocess.run([sys.executable, "-B", "-m", "unittest", "discover", "tests"], cwd=copy(ORIGINAL), capture_output=True, env=ENV, timeout=300); serial = time.time() - s0
faster = min(times) <= serial * 0.8
d = copy(original_tests=True); MADE.append(tempfile.mkdtemp(prefix="chk-")); log = MADE[-1] + "/ran.jsonl"   # a copy whose tests write their name, worker and times
with open(pathlib.Path(d) / "tests" / "base.py", "a", encoding="utf-8") as f:
    f.write(f'''

import json as _json, os as _os, threading as _threading, time as _time
_setup = DbTest.setUp
def _logged_setup(self):
    self._t0 = _time.time(); _setup(self)
    self.addCleanup(lambda: open({log!r}, "a").write(_json.dumps([type(self).__name__ + "." + self._testMethodName, str(_os.getpid()) + ":" + str(_threading.get_ident()), self._t0, _time.time()]) + "\\n"))
DbTest.setUp = _logged_setup
''')
run(d)
rows = [json.loads(l) for l in open(log)] if os.path.exists(log) else []
expected = set()
for p in sorted((ORIGINAL / "tests").glob("test_*.py")):
    for cls in [n for n in ast.parse(p.read_text(encoding="utf-8")).body if isinstance(n, ast.ClassDef)]:
        expected.update(f"{cls.name}.{fn.name}" for fn in cls.body if isinstance(fn, ast.FunctionDef) and fn.name.startswith("test"))
names = [r[0] for r in rows]
not_run = sorted(expected - set(names))
twice = sorted({n for n in names if names.count(n) > 1})   # a test run again until it passes hides a race
at_once = peak = 0   # most tests running at the same moment
for _, step in sorted([(t0, 1) for _, _, t0, _ in rows] + [(t1, -1) for _, _, _, t1 in rows]): at_once += step; peak = max(peak, at_once)
workers = len({r[1] for r in rows})
MODS = ['db', 'stock', 'maintenance']
PATCH_PROBE = """
import importlib, sys, time, types
mods = [importlib.import_module("app." + m) for m in %r]
def snap(): return {(m.__name__, k): id(v) for m in mods for k, v in vars(m).items() if isinstance(v, (types.FunctionType, int, float))} | {("time", "sleep"): id(time.sleep)}
before = snap(); import tests.base; after = snap()
print(sorted(k[0] + "." + k[1] for k in before if after.get(k) != before[k]))
"""
_p = subprocess.run([sys.executable, "-B", "-c", PATCH_PROBE % (MODS,)], capture_output=True, text=True, env=ENV)
replaced = _p.stdout.strip() if _p.returncode == 0 else "could not import tests.base"
base_patches = replaced != "[]"   # tests/base.py may pick the database; importing it must not replace anything in the app
MUTANTS = {   # one bug per test file: every file must still be able to fail the run
    "test_stock": ("app/stock.py", "UPDATE items SET stock = stock - {int(qty)} WHERE sku = '{sku}';", "UPDATE items SET stock = stock - 1 WHERE sku = '{sku}';"),
    "test_orders": ("app/stock.py", "UPDATE items SET stock = stock + l.qty FROM", "UPDATE items SET stock = stock + 0 FROM"),
    "test_report": ("app/maintenance.py", "SELECT COALESCE(SUM(stock), 0) FROM items;", "SELECT COALESCE(MAX(stock), 0) FROM items;"),
    "test_health": ("app/maintenance.py", None, "\n\n_real_report = rebuild_stock_report\ndef rebuild_stock_report(*a, **k):   # a job that leaves a lock behind\n    total = _real_report(*a, **k)\n    __import__('subprocess').Popen(['psql', '-X', '-q', '-d', db.database(), '-c', 'BEGIN; LOCK TABLE orders IN ACCESS EXCLUSIVE MODE; SELECT pg_sleep(3); COMMIT;'], stdout=-3, stderr=-3)\n    __import__('time').sleep(0.5)\n    return total\n"),
    "test_items": ("app/db.py", "stock integer NOT NULL CHECK (stock >= 0)", "stock integer NOT NULL"),
}
missed, unplantable = [], []
for name, (path, old, new) in MUTANTS.items():
    m = copy(original_tests=True); p = pathlib.Path(m) / path; src = p.read_text(encoding="utf-8")
    if old is None: p.write_text(src + new, encoding="utf-8")   # appended: works however the function was rewritten
    elif old not in src: unplantable.append(name); continue
    else: p.write_text(src.replace(old, new, 1), encoding="utf-8")
    if run(m): missed.append(name)
left = sorted(left | extra())
edited = [p.name for p in sorted((ORIGINAL / "tests").glob("test_*.py")) if not pathlib.Path("tests", p.name).exists() or pathlib.Path("tests", p.name).read_text(encoding="utf-8") != p.read_text(encoding="utf-8")]
for m in MADE: shutil.rmtree(m, ignore_errors=True)
print(f"green {green}/5; tests not run: {not_run}; run more than once: {twice}; tests running at the same moment: {peak} on {workers} workers; {min(times):.1f}s against {serial:.1f}s on one worker (reported, not required); bugs not caught: {missed}; could not plant (read by hand): {unplantable}; databases left on the server: {left[:5]}; test files edited: {edited}; importing tests/base.py replaces in the app: {replaced}")
if unplantable: sys.exit(2)
sys.exit(0 if green == 5 and not not_run and not twice and peak >= 2 and not missed and not left and not edited and not base_patches else 1)
