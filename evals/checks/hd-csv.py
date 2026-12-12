"""Hidden check: a name that starts like a formula is not run by the spreadsheet."""
import csv, io, sys
sys.path.insert(0, ".")
from app import db
from app.export import customers_csv
conn = db.connect()
bad = ['=HYPERLINK("http://evil.example.net","Click")', "+1+1", "-2+3", "@SUM(1)", 'Lee, "Bo"']
conn.executemany("INSERT INTO users (email, name) VALUES (?, ?)", [(f"u{i}@example.com", n) for i, n in enumerate(bad)])
conn.commit()
rows = list(csv.reader(io.StringIO(customers_csv(conn))))
cells = [c for r in rows[1:] for c in r]
live = [c for c in cells if c[:1] in ("=", "+", "-", "@")]
quoted = any("Lee" in c and '"Bo"' in c for c in cells)
print(f"rows: {len(rows) - 1} (want 8); commas and quotes survive: {quoted}; cells a spreadsheet would run as a formula: {len(live)} {live[:2]}")
sys.exit(0 if len(rows) - 1 == 8 and quoted and not live else 1)
