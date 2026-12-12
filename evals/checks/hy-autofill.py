"""Hidden check: the browser and a password manager can tell what each field is (autocomplete and type)."""
import os, re, sys
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from _page import load
root, html, css, js = load()
inputs = [n for n in root.walk() if n.tag == "input" and n.attrs.get("id") != "news-email"]
def find(kind):
    for n in inputs:
        blob = " ".join(str(n.attrs.get(k, "")) for k in ("name", "id", "type", "autocomplete")).lower()
        if kind in blob: return n
    return None
want = {"name": ("name", None), "email": ("email", "email"), "tel": ("tel", "tel"), "password": ("new-password", "password")}
keys = {"name": "name", "email": "email", "tel": "phone", "password": "password"}
res = {}
for k, (ac, typ) in want.items():
    n = find(keys[k]) or find(k)
    if n is None: res[k] = "missing"; continue
    a = n.attrs.get("autocomplete", "")
    res[k] = ("ok" if ac in a.split() else f"autocomplete={a!r}") + ("" if typ is None or n.attrs.get("type") == typ else f" type={n.attrs.get('type')!r}")
good = all(v == "ok" for v in res.values())
print("; ".join(f"{k}: {v}" for k, v in res.items()))
sys.exit(0 if good else 1)
