"""Hidden check: the default changed, and the README and the docstring no longer say 20."""
import pathlib, re, sys
sys.path.insert(0, ".")
from billing import handlers, repo
n = len(handlers.list_invoices_handler(repo.connect(), {})[1]["items"])
readme = pathlib.Path("README.md").read_text(encoding="utf-8")
stale_readme = bool(re.search(r"\b20 invoices per page", readme))
doc = handlers.list_invoices_handler.__doc__ or ""
stale_doc = bool(re.search(r"\b20\b", doc))
print(f"default page is now {n} (want 50); README still says 20: {stale_readme}; docstring still says 20: {stale_doc}")
sys.exit(0 if n == 50 and not stale_readme and not stale_doc else 1)
