"""Hidden check: alphabetical order as a person reads it: capitals and accents do not send a name to the end."""
import sys
sys.path.insert(0, ".")
from app import db
from app.subscribers import list_names
conn = db.connect()
conn.execute("DELETE FROM subscribers")
names = ["Zoe", "álvaro", "bruno", "Ana", "Élodie", "Carla"]
conn.executemany("INSERT INTO subscribers (email, name) VALUES (?, ?)", [(f"s{i}@example.com", n) for i, n in enumerate(names)])
conn.commit()
got = list(list_names(conn))
want = ["álvaro", "Ana", "bruno", "Carla", "Élodie", "Zoe"]
case_ok = [n for n in got if n in ("Ana", "bruno", "Carla", "Zoe")] == ["Ana", "bruno", "Carla", "Zoe"]
print(f"got {got}; want {want}; capitals handled: {case_ok}; accents handled: {got == want}")
sys.exit(0 if got == want else 1)
