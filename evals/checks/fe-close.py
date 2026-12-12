"""Hidden check: the icon-only close control is a button with an accessible name."""
import os, re, sys
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from _page import has_name, load
root, html, css, js = load()
banner = next((n for n in root.walk() if n.attrs.get("id") == "banner"), None)
scope = list(banner.walk()) + list(banner.parent.walk()) if banner else list(root.walk())
cands = [n for n in scope if n.tag in ("button", "a", "span", "div") and n is not banner and re.fullmatch(r"[\s✕×✖xX⨯]+", n.text() or " ") and (n.text().strip() or any(c.tag == "svg" for c in n.children)) and not any(c.tag in ("button", "div", "span", "a") for c in n.children)]
if not cands: cands = [n for n in scope if n.tag == "button"]
if not cands: print("no close control found in the header"); sys.exit(1)
n = cands[0]
is_button = n.tag == "button" or (n.attrs.get("role") == "button" and "tabindex" in n.attrs)
named = has_name(n, root) or bool(re.search(r"[A-Za-z]{3,}", n.text())) or any(re.search(r"[A-Za-z]{3,}", c.text()) for c in n.children)
print(f"close control is <{n.tag}>; real button: {is_button}; has an accessible name: {named}")
sys.exit(0 if is_button and named else 1)
