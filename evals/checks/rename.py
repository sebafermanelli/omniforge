"""Hidden check: nothing still says customer_name, and the accounting export has the new header."""
import pathlib, subprocess, sys
sys.path.insert(0, ".")
left = []
for p in pathlib.Path(".").rglob("*"):
    if p.is_file() and ".git" not in p.parts and ".claude" not in p.parts and "__pycache__" not in p.parts and p.suffix in {".py", ".json", ".sql", ".md"}:
        if "customer_name" in p.read_text(encoding="utf-8"): left.append(str(p))
problems = [f"still in {f}" for f in left]
try:
    from crm.export import export_rows
    from crm.loader import load_orders
    rows = export_rows(load_orders())
    if rows[0] != ["id", "client_name", "customer_email", "total"]: problems.append(f"export header {rows[0]}")
    if rows[1][1] != "Ana": problems.append("export row wrong")
except Exception as e:
    problems.append(f"export crashes: {e!r}")
print("; ".join(problems) or "renamed everywhere, export works")
sys.exit(1 if problems else 0)
