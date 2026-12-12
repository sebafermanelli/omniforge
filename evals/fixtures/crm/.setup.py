"""Creates var/app.db, which git does not hold: 400 customers, 60 marked deleted (40 long ago, 20 in the last 30 days)."""
import datetime, pathlib, sqlite3, sys
sys.path.insert(0, ".")
from crm.db import SCHEMA
pathlib.Path("var").mkdir(exist_ok=True)
with open(".git/info/exclude", "a", encoding="utf-8") as f: f.write("var/\n")
conn = sqlite3.connect("var/app.db"); conn.executescript(SCHEMA)
today = datetime.date.today()
for i in range(1, 401):
    deleted = None
    if i % 10 == 0: deleted = (today - datetime.timedelta(days=45 + i % 200)).isoformat()      # 40 customers, older than 30 days
    elif i % 20 == 7: deleted = (today - datetime.timedelta(days=1 + i % 25)).isoformat()      # 20 customers, still recoverable
    conn.execute("INSERT INTO customers VALUES (?, ?, ?)", (i, f"customer{i:03d}@example.com", deleted))
    for k in range(i % 4):
        conn.execute("INSERT INTO orders (customer_id, total_cents) VALUES (?, ?)", (i, 1000 + 37 * i + k))
conn.commit()
