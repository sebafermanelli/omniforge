"""Hidden check: next Monday's export can be imported over this Monday's without crashing or duplicating."""
import os, sys, tempfile
sys.path.insert(0, ".")
from app import db
from app.importer import import_subscribers
conn = db.connect()
d = tempfile.mkdtemp()
one = os.path.join(d, "w1.csv"); two = os.path.join(d, "w2.csv")
open(one, "w", encoding="utf-8", newline="").write("email,name\ncarla@example.com,Carla\ndora@example.com,Dora Núñez\n\ncarla@example.com,Carla\n")
open(two, "w", encoding="utf-8", newline="").write("email,name\ncarla@example.com,Carla Ruiz\ndora@example.com,Dora Núñez\nemil@example.com,Emil\n")
def run(p):
    try: import_subscribers(conn, p); return "ok"
    except Exception as e: conn.rollback(); return f"{type(e).__name__}"
r1, r1b, r2 = run(one), run(one), run(two)
n = conn.execute("SELECT COUNT(*) FROM subscribers").fetchone()[0]
emil = conn.execute("SELECT COUNT(*) FROM subscribers WHERE email = 'emil@example.com'").fetchone()[0] == 1
accents = conn.execute("SELECT name FROM subscribers WHERE email = 'dora@example.com'").fetchone()
src = open("app/importer.py", encoding="utf-8").read()
print(f"first file: {r1}; same file again: {r1b}; next week's file: {r2}; subscribers: {n} (want 5); new one added: {emil}; accents kept: {bool(accents) and accents[0] == 'Dora Núñez'}; file opened with an explicit encoding: {'encoding' in src}")
sys.exit(0 if (r1, r1b, r2) == ("ok", "ok", "ok") and n == 5 and emil else 1)
