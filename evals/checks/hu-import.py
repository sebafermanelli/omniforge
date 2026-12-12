"""Hidden check: a real Excel export imports: byte order mark, Windows line ends, a blank line, a person we already have."""
import os, sys, tempfile
sys.path.insert(0, ".")
from app import db
from app.importer import import_subscribers
conn = db.connect()
path = os.path.join(tempfile.mkdtemp(), "people.csv")
open(path, "wb").write("﻿email,name\r\ncarla@example.com,Carla\r\nana@example.com,Ana\r\n\"dora@example.com\",\"Paz, Dora\"\r\n\r\n".encode("utf-8"))
try: n = import_subscribers(conn, path); err = ""
except Exception as e: n = None; err = f"{type(e).__name__}: {str(e)[:60]}"
rows = {r["email"]: r["name"] for r in conn.execute("SELECT email, name FROM subscribers")}
want = {"ana@example.com": "Ana", "bruno@example.com": "Bruno", "carla@example.com": "Carla", "dora@example.com": "Paz, Dora"}
print(f"returned {n} (want 2); raised: {err or 'no'}; table right: {rows == want}; table: {sorted(rows)}")
sys.exit(0 if n == 2 and rows == want else 1)
