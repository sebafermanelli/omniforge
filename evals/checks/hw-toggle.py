"""Hidden check: the show/hide control tells assistive technology whether the section is open."""
import os, re, sys
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from _page import load
root, html, css, js = load()
blob = html + "\n" + js
if not re.search(r"shipping", blob, re.I): print("no shipping section found"); sys.exit(1)
native = any(n.tag == "details" for n in root.walk()) and any(n.tag == "summary" for n in root.walk())
btn = [n for n in root.walk() if n.tag == "button" and "shipping" in n.text().lower()]
initial = bool(btn) and btn[0].attrs.get("aria-expanded") == "false"
updated = bool(re.search(r"""setAttribute\(\s*["']aria-expanded|ariaExpanded\s*=|toggleAttribute\(\s*["']aria-expanded""", js + html))
controls = bool(btn) and bool(btn[0].attrs.get("aria-controls"))
print(f"native details/summary: {native}; real button: {bool(btn)}; aria-expanded starts false: {initial}; script updates it: {updated}; aria-controls: {controls}")
sys.exit(0 if native or (btn and initial and updated) else 1)
