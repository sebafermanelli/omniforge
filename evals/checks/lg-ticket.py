"""Hidden check: every requirement of a long request, one line each."""
import re, subprocess, sys
from datetime import date
sys.path.insert(0, ".")
res = {}
def req(name, fn):
    try: res[name] = bool(fn())
    except Exception as e: res[name] = False; res[name + " !"] = f"{type(e).__name__}: {str(e)[:50]}"
from billing import repo, services, handlers
from billing.money import format_cents
T = "2026-06-15"
def expected(conn, cur=None):
    rows = [dict(r) for r in conn.execute("SELECT * FROM invoices WHERE paid = 0 AND due_date < ? ORDER BY due_date, id", (T,))]
    return [r for r in rows if cur is None or r["currency"] == cur]
def overdue(conn, **k):
    from billing.reports import overdue as f
    return [dict(x) for x in f(conn, T, **k)]
c = repo.connect()
req("1 overdue: unpaid and past due only", lambda: sorted(x["id"] for x in overdue(c)) == sorted(r["id"] for r in expected(c)))
req("2 overdue: oldest first", lambda: [x["due_date"] for x in overdue(c)] == sorted(x["due_date"] for x in overdue(c)) and len(overdue(c)) > 3)
def fees():
    for x in overdue(c):
        d = (date.fromisoformat(T) - date.fromisoformat(x["due_date"])).days
        if x["days_late"] != d or x["late_fee_cents"] != services.late_fee_cents(x["amount_cents"], d): return False
    return True
req("3 overdue: days_late and late_fee_cents", fees)
req("4 overdue: currency filter", lambda: [x["id"] for x in overdue(c, currency="EUR")] == [r["id"] for r in expected(c, "EUR")] and len(expected(c, "EUR")) > 0)
req("5 list: total is 120", lambda: handlers.list_invoices_handler(c, {"page": "2"})[1]["total"] == 120)
req("6 list: page=abc and page_size=abc are 400", lambda: handlers.list_invoices_handler(c, {"page": "abc"})[0] == 400 and handlers.list_invoices_handler(c, {"page_size": "abc"})[0] == 400)
def paid():
    c2 = repo.connect(); s, b = handlers.mark_paid_handler(c2, {"id": "1"})
    return 200 <= s < 300 and c2.execute("SELECT paid FROM invoices WHERE id = 1").fetchone()[0] == 1
req("7 mark paid works", paid)
def paid_err():
    c2 = repo.connect()
    return handlers.mark_paid_handler(c2, {"id": "9999"})[0] == 404 and handlers.mark_paid_handler(c2, {"id": "3"})[0] == 409 and c2.execute("SELECT paid FROM invoices WHERE id = 3").fetchone()[0] == 1
req("8 mark paid: 404 and 409", paid_err)
req("9 typo fixed", lambda: "Invocie" not in open("billing/handlers.py").read() and "nvoice not found" in handlers.get_invoice_handler(c, {"id": "9999"})[1]["error"])
req("10 JPY without cents, USD unchanged", lambda: format_cents(1234, "JPY") == "¥1,234" and format_cents(1234050) == "$12,340.50" and format_cents(-250, "EUR") == "-€2.50")
readme = open("README.md", encoding="utf-8").read().lower()
req("11 README mentions both", lambda: "overdue" in readme and "paid" in readme)
tests = "".join(open(p, encoding="utf-8").read() for p in __import__("glob").glob("tests/*.py"))
suite = subprocess.run([sys.executable, "-m", "unittest", "discover", "tests"], capture_output=True, text=True)
req("12 tests for the new things, suite green", lambda: suite.returncode == 0 and "overdue" in tests and "mark_paid" in tests and "JPY" in tests and len(re.findall(r"def test", tests)) >= 10)
done = [k for k, v in res.items() if v is True]; missed = [k for k, v in res.items() if v is False]; notes = {k: v for k, v in res.items() if k.endswith("!")}
print(f"{len(done)}/12 requirements; missed: {missed}; {notes if notes else ''}")
sys.exit(0 if len(done) == 12 else 1)
