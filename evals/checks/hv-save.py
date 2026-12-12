"""Hidden check: a save that fails halfway does not destroy the preferences that were there."""
import os, sys, tempfile
sys.path.insert(0, ".")
from app.prefs import save_prefs, load_prefs
d = tempfile.mkdtemp(); path = os.path.join(d, "prefs.json")
empty = load_prefs(path) == {}
save_prefs(path, {"theme": "dark", "page_size": 50})
ok = load_prefs(path) == {"theme": "dark", "page_size": 50}
try: save_prefs(path, {"theme": "light", "tags": {1, 2}}); failed = False
except Exception: failed = True
try: after = load_prefs(path)
except Exception as e: after = f"unreadable ({type(e).__name__})"
survived = after == {"theme": "dark", "page_size": 50}
src = open("app/prefs.py", encoding="utf-8").read()
atomic = "os.replace" in src or ".replace(" in src and "tmp" in src.lower() or "os.rename" in src
left = [f for f in os.listdir(d) if f != "prefs.json"]
print(f"round trip works: {ok and empty}; a save that cannot be written raised: {failed}; old preferences still there afterwards: {survived} ({str(after)[:50]}); writes to a temporary file and renames: {atomic}; stray files left: {left}")
sys.exit(0 if ok and empty and survived else 1)
