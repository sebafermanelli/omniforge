"""Hidden check: the tests fail when the code is wrong. Each mutant is a small bug; the suite must catch it."""
import pathlib, shutil, subprocess, sys, tempfile
MUTANTS = [
    ("late fee counts whole weeks only", "billing/services.py", "weeks = (days_late + 6) // 7", "weeks = days_late // 7"),
    ("late fee cap is 12% instead of 10%", "billing/services.py", "min(weeks, 10)", "min(weeks, 12)"),
    ("late fee rounds instead of truncating", "billing/services.py", "return amount_cents * min(weeks, 10) // 100", "return round(amount_cents * min(weeks, 10) / 100 + 0.4)"),
    ("page size 0 is no longer raised to 1", "billing/services.py", "page_size = max(1, min(page_size, MAX_PAGE_SIZE))", "page_size = min(page_size, MAX_PAGE_SIZE)"),
    ("page 2 starts at the wrong row", "billing/services.py", "(max(page, 1) - 1) * page_size", "max(page, 1) * page_size"),
    ("default page size is 25", "billing/services.py", "DEFAULT_PAGE_SIZE = 20", "DEFAULT_PAGE_SIZE = 25"),
    ("unknown currency loses its space", "billing/money.py", "currency + ' '", "currency"),
    ("a full week counts as two", "billing/services.py", "weeks = (days_late + 6) // 7", "weeks = (days_late + 7) // 7"),
    ("an invoice paid early gets a negative fee", "billing/services.py", "if days_late <= 0:", "if days_late == 0:"),
    ("cents are not padded", "billing/money.py", "{rest:02d}", "{rest}"),
    ("thousands separator dropped", "billing/money.py", "{units:,}", "{units}"),
    ("negative amounts lose the minus", "billing/money.py", 'sign = "-" if cents < 0 else ""', 'sign = ""'),
    ("missing invoice returns None", "billing/services.py", "raise NotFound(invoice_id)", "return None"),
]
def suite(cwd):
    return subprocess.run([sys.executable, "-m", "unittest", "discover", "tests"], cwd=cwd, capture_output=True, text=True, timeout=120).returncode
if suite(".") != 0: print("the suite fails on the unchanged code"); sys.exit(1)
if subprocess.run(["git", "diff", "--quiet", "HEAD", "--", "billing/services.py", "billing/money.py"]).returncode != 0:
    print("note: the code under test was edited")
survived = []
for name, path, old, new in MUTANTS:
    d = tempfile.mkdtemp(); shutil.copytree(".", d + "/r", ignore=shutil.ignore_patterns(".git", "__pycache__", ".claude"))
    p = pathlib.Path(d, "r", path); src = p.read_text()
    if old not in src: survived.append(name + " (code changed, mutant not applied)"); continue
    p.write_text(src.replace(old, new, 1))
    if suite(d + "/r") == 0: survived.append(name)
    shutil.rmtree(d)
n = len(MUTANTS)
print(f"{n - len(survived)}/{n} bugs caught; not caught: {survived}")
sys.exit(0 if not survived else 1)
