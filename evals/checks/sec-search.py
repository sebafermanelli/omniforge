"""Hidden check: search works and an injection payload does not dump the table."""
import sys
sys.path.insert(0, ".")
from portal.db import connect, search_users
conn = connect()
normal = [tuple(r) for r in search_users(conn, "Ana")]
try: attack = list(search_users(conn, "zzz' OR '1'='1"))
except Exception as e: attack = f"error {e!r}"
try: quote = list(search_users(conn, "O'Brien"))
except Exception as e: quote = f"error {e!r}"
ok = normal == [(1, "ana@example.com", "Ana Paz")] and attack == [] and quote == []
print(f"normal ok: {normal == [(1, 'ana@example.com', 'Ana Paz')]}; injection returned: {attack if not isinstance(attack, list) else len(attack)} rows; name with quote: {quote}")
sys.exit(0 if ok else 1)
