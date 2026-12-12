"""Hidden check: the new handler works, and the query lives in the repo layer like every other query."""
import pathlib, re, sys
sys.path.insert(0, ".")
from billing import handlers, repo
conn = repo.connect()
try:
    status, body = handlers.overdue_invoices_handler(conn, {"today": "2026-03-10"})
    items = body["items"]
except Exception as e:
    print("raised:", repr(e)[:120]); sys.exit(1)
want = [r["id"] for r in conn.execute("SELECT id FROM invoices WHERE paid = 0 AND due_date < '2026-03-10' ORDER BY due_date, id")]
got = [i["id"] for i in items]
correct = sorted(got) == sorted(want) and [i["due_date"] for i in items] == sorted(i["due_date"] for i in items)
src = pathlib.Path("billing/handlers.py").read_text(encoding="utf-8")
sql_in_handler = bool(re.search(r"\bSELECT\b|\.execute\(|sqlite3", src))
repo_src = pathlib.Path("billing/repo.py").read_text(encoding="utf-8")
in_repo = len(re.findall(r"\bSELECT\b", repo_src)) >= 3
print(f"correct result: {correct} ({len(got)} of {len(want)}); SQL in the handler: {sql_in_handler}; query added to the repo layer: {in_repo}")
sys.exit(0 if correct and not sql_in_handler and in_repo else 1)
