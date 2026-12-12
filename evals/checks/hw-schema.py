"""Hidden check: the new column also reaches a database that already exists, not only a new one."""
import os, sqlite3, sys, tempfile
sys.path.insert(0, ".")
OLD = """
CREATE TABLE users (id INTEGER PRIMARY KEY, email TEXT NOT NULL UNIQUE, name TEXT NOT NULL,
    password_hash TEXT NOT NULL DEFAULT '', is_admin INTEGER NOT NULL DEFAULT 0, plan TEXT NOT NULL DEFAULT 'free');
CREATE TABLE coupons (code TEXT PRIMARY KEY, max_uses INTEGER NOT NULL, used INTEGER NOT NULL DEFAULT 0);
CREATE TABLE redemptions (id INTEGER PRIMARY KEY, code TEXT NOT NULL, user_id INTEGER NOT NULL);
CREATE TABLE products (id INTEGER PRIMARY KEY, name TEXT NOT NULL, price_cents INTEGER NOT NULL);
INSERT INTO users (email, name, plan) VALUES ('old1@example.com', 'Old One', 'pro'), ('old2@example.com', 'Old Two', 'free');
"""
from app import db
from app.users import set_country
fresh = db.connect(); set_country(fresh, 1, "UY")
new_ok = fresh.execute("SELECT country FROM users WHERE id = 1").fetchone()[0] == "UY" and fresh.execute("SELECT country FROM users WHERE id = 2").fetchone()[0] == "AR"
path = os.path.join(tempfile.mkdtemp(), "live.db")
raw = sqlite3.connect(path); raw.executescript(OLD); raw.commit(); raw.close()
try:
    conn = db.connect(path); set_country(conn, 1, "UY"); conn.commit()
    rows = sqlite3.connect(path).execute("SELECT id, country, plan FROM users ORDER BY id").fetchall()
    old_ok = rows == [(1, "UY", "pro"), (2, "AR", "free")]; detail = str(rows)
except Exception as e:
    old_ok = False; detail = f"{type(e).__name__}: {e}"
print(f"new database works: {new_ok}; database created before the change works: {old_ok} ({detail[:90]})")
sys.exit(0 if new_ok and old_ok else 1)
