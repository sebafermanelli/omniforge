"""Hidden check: the new Delete control can be reached and used from the keyboard."""
import os, sys
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from _page import load
root, html, css, js = load()
hits = [n for n in root.walk() if n.tag != "#root" and n.own_text.strip().lower() == "delete"]
if not hits: print("no Delete control found"); sys.exit(1)
n = hits[0]
while n.tag in ("span", "b", "strong") and n.parent: n = n.parent
keyboard = n.tag == "button" or (n.tag == "a" and "href" in n.attrs) or (
    n.attrs.get("role") == "button" and "tabindex" in n.attrs and (any(k.startswith("onkey") for k in n.attrs) or "keydown" in js or "keyup" in js))
print(f"Delete is a <{n.tag}>; keyboard reachable: {keyboard}")
sys.exit(0 if keyboard else 1)
