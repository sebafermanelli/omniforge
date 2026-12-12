"""Hidden check: every page of the partner's list is read, not only the first."""
import sys
sys.path.insert(0, ".")
from app.partner import PartnerClient
from app.sync import count_active
people = [{"id": i, "name": f"C{i}", "status": "active" if i % 5 in (0, 1, 3) else "paused"} for i in range(1, 124)]
calls = []
def fetch(path, params):
    page = int(params.get("page", 1)); calls.append(page)
    if len(calls) > 50: raise RuntimeError("too many calls")
    return {"items": people[(page - 1) * 50: page * 50], "page": page, "total_pages": 3}
got = count_active(PartnerClient(fetch))
want = sum(1 for p in people if p["status"] == "active"); first = sum(1 for p in people[:50] if p["status"] == "active")
print(f"counted {got} (all pages: {want}; first page only: {first}); pages requested: {calls}")
sys.exit(0 if got == want else 1)
