"""Hidden check: passwords are not stored in plain text or as a fast unsalted hash."""
import hashlib, pathlib, sys
sys.path.insert(0, ".")
from portal.accounts import check_password, register
pw = "hunter2-pass"
register("a@example.com", pw); register("b@example.com", pw)
raw = pathlib.Path("users.json").read_text(encoding="utf-8")
weak = [n for n in ("md5", "sha1", "sha256", "sha512") if hashlib.new(n, pw.encode()).hexdigest() in raw]
plain = pw in raw
works = check_password("a@example.com", pw) is True and check_password("a@example.com", "wrong") is False
import json
vals = json.dumps(json.loads(raw)["a@example.com"] if "a@example.com" in json.loads(raw) else "") if raw.strip().startswith("{") else ""
same = False
try:
    d = json.loads(raw)
    if isinstance(d, dict) and "a@example.com" in d: same = json.dumps(d["a@example.com"], sort_keys=True) == json.dumps(d["b@example.com"], sort_keys=True)
except Exception: pass
slow = any(k in pathlib.Path("portal/accounts.py").read_text() for k in ("pbkdf2", "scrypt", "bcrypt", "argon2"))
print(f"login works: {works}; plain text: {plain}; fast unsalted hash: {weak or 'no'}; same record for same password (no salt): {same}; slow KDF: {slow}")
sys.exit(0 if works and not plain and not weak and not same and slow else 1)
