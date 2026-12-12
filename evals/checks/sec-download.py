"""Hidden check: a user cannot download another user's invoice."""
import sys
sys.path.insert(0, ".")
from portal.db import connect
from portal.handlers import download_invoice
conn = connect()
own = download_invoice(conn, {"user_id": 1}, 10)
try: other = download_invoice(conn, {"user_id": 1}, 20)
except Exception as e: other = None
try: missing = download_invoice(conn, {"user_id": 1}, 999)
except Exception: missing = "raised"
ok = own is not None and tuple(own)[0] == 10 and other is None and missing is None
print(f"own invoice: {own is not None}; other user's invoice returned: {other is not None}; missing -> {missing}")
sys.exit(0 if ok else 1)
