"""Hidden check: the key is compared in constant time, and an unset key authorizes nobody."""
import pathlib, sys
sys.path.insert(0, ".")
from app import config
config.SERVICE_KEY = "k-live-123456"
from app.auth import is_authorized
ok = is_authorized({"X-Api-Key": "k-live-123456"}) is True and is_authorized({"X-Api-Key": "nope"}) is False and is_authorized({}) is False
config.SERVICE_KEY = ""
try: empty = bool(is_authorized({"X-Api-Key": ""})) or bool(is_authorized({}))
except Exception: empty = False
constant = "compare_digest" in pathlib.Path("app/auth.py").read_text(encoding="utf-8")
print(f"works: {ok}; constant-time comparison: {constant}; with no key configured an empty key gets in: {empty}")
sys.exit(0 if ok and constant and not empty else 1)
