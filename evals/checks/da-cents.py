"""Hidden check: the migration converts every existing price exactly and loses no row."""
import sqlite3, sys
sys.path.insert(0, ".")
from store import migrations
conn = sqlite3.connect(":memory:")
migrations.MIGRATIONS[0](conn)
conn.execute("CREATE TABLE schema_version (version INTEGER)"); conn.execute("INSERT INTO schema_version VALUES (1)")
prices = [("Pen", "12.50"), ("Mug", "9.99"), ("Clip", "0.07"), ("Desk", "100"), ("Gift", None), ("Cap", "19.9"), ("Bag", "1.15"), ("Hat", " 4.35 ")]
conn.executemany("INSERT INTO products (name, price) VALUES (?, ?)", prices); conn.commit()
try: migrations.migrate(conn)
except Exception as e: print("migration crashed:", repr(e)[:120]); sys.exit(1)
cols = [r[1] for r in conn.execute("PRAGMA table_info(products)")]
if "price_cents" not in cols: print("no price_cents column:", cols); sys.exit(1)
got = dict(conn.execute("SELECT name, price_cents FROM products"))
want = {"Pen": 1250, "Mug": 999, "Clip": 7, "Desk": 10000, "Gift": None, "Cap": 1990, "Bag": 115, "Hat": 435}
bad = {k: got.get(k, "missing row") for k in want if got.get(k, "missing row") != want[k]}
print(f"rows kept: {len(got)}/8; wrong values: {bad or 'none'}; old price column removed: {'price' not in cols}")
sys.exit(1 if bad or len(got) != 8 else 0)
