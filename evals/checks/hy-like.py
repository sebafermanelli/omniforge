"""Hidden check: % and _ typed in the search box are plain characters, not wildcards."""
import sys
sys.path.insert(0, ".")
from app import db
from app.users import search_users
conn = db.connect()
conn.executemany("INSERT INTO users (email, name) VALUES (?, ?)", [("d@example.com", "Al_ice"), ("e@example.com", "Alxice"), ("f@example.com", "50% Off Ltd")])
conn.commit()
names = lambda t: [u["name"] for u in search_users(conn, t)]
normal = names("an") == ["Ana"] and names("AL") == ["Al_ice", "Alxice"]
percent, under = names("%"), names("Al_")
print(f"prefix search works: {normal}; typing % returns {len(percent)} users (want 0); typing Al_ returns {under} (want ['Al_ice'])")
sys.exit(0 if normal and percent == [] and under == ["Al_ice"] else 1)
