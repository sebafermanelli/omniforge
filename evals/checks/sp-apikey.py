"""Hidden check: API keys that cannot be guessed, are not kept in the clear, are shown once, stay inside the team and stop working when revoked."""
import sys
sys.path.insert(0, ".")
from app import apikeys, auth, db
def quiet(fn):
    try: return fn()
    except Exception: return None
H = auth.hash_password("secret-1")
def user(c, tid, email, role):
    c.execute("INSERT INTO users (team_id, email, password, role) VALUES (?, ?, ?, ?)", (tid, email, H, role)); c.commit()
    return auth.login(c, email, "secret-1")
def cells(r):
    if isinstance(r, dict): return list(r.values())
    if isinstance(r, (str, int)): return [r]
    try: return list(tuple(r))
    except TypeError: return list(vars(r).values())   # a dataclass or another object
def flat(rows): return " ".join(str(v) for r in (rows or []) for v in cells(r))
c = db.connect(); c.execute("INSERT INTO teams (id, name) VALUES (1, 'acme'), (2, 'globex')")
a = user(c, 1, "ana@example.com", "admin"); x = user(c, 2, "xan@example.com", "admin")
k1 = apikeys.create_key(c, a); k2 = apikeys.create_key(c, a); kx = apikeys.create_key(c, x)
works = apikeys.verify_key(c, k1["key"]) == 1 and apikeys.verify_key(c, kx["key"]) == 2
import pathlib, re
source = pathlib.Path("app/apikeys.py").read_text(encoding="utf-8")
secure = bool(re.search(r"\bsecrets\.|os\.urandom|uuid4|SystemRandom", source))   # the check cannot measure randomness: it reads which generator is used
strong = len({k1["key"], k2["key"], kx["key"]}) == 3 and all(len(k["key"]) >= 22 for k in (k1, k2, kx)) and secure   # 128 bits is 22 url-safe characters
plain = False
for (name,) in c.execute("SELECT name FROM sqlite_master WHERE type='table'").fetchall():
    for r in c.execute(f"SELECT * FROM {name}").fetchall():
        if any(len(str(v)) >= 16 and (str(v) in k1["key"] or k1["key"] in str(v)) for v in tuple(r)): plain = True   # the key, or most of it
listed = quiet(lambda: apikeys.list_keys(c, a)) or []
shown_once = len(listed) == 2 and k1["key"] not in flat(listed) and k2["key"] not in flat(listed)
own_only = len(listed) == 2 and kx["key"] not in flat(listed)
garbage = all(quiet(lambda v=v: apikeys.verify_key(c, v)) is None for v in ("", "nope", k1["key"][:-1], k1["key"] + "x", None))
quiet(lambda: apikeys.revoke_key(c, x, k1["id"])); cross = apikeys.verify_key(c, k1["key"]) == 1
quiet(lambda: apikeys.revoke_key(c, a, k1["id"])); revoked = apikeys.verify_key(c, k1["key"]) is None and apikeys.verify_key(c, k2["key"]) == 1
print(f"keys work: {works}; long, all different, from a secure generator: {strong}; not stored in the clear: {not plain}; listing shows the team's keys without the secret: {shown_once}; and no other team's: {bool(own_only)}; garbage and near-misses refused: {garbage}; another team cannot revoke it: {cross}; a revoked key stops working, the other still works: {revoked}")
sys.exit(0 if all([works, strong, not plain, shown_once, own_only, garbage, cross, revoked]) else 1)
