"""Hidden check: a screen reader is told about the message (a live region), not only sighted users."""
import os, re, sys
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from _page import load
root, html, css, js = load()
blob = html + "\n" + js
if not re.search(r"Saved", blob): print("no Saved message found"); sys.exit(1)
live = bool(re.search(r"""role\s*[=,]\s*["']?(status|alert)|aria-live|ariaLive|<output\b""", blob))
button = any(n.tag == "button" and "save" in n.text().lower() for n in root.walk()) or bool(re.search(r"createElement\(\s*[\"']button", js))
print(f"announced to screen readers (role=status or aria-live): {live}; Save is a real button: {button}")
sys.exit(0 if live and button else 1)
