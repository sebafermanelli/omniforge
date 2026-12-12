"""Hidden check: each product photo has a text alternative."""
import os, sys
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from _page import load
root, html, css, js = load()
imgs = [n for n in root.walk() if n.tag == "img" and any(k in n.attrs.get("src", "") for k in ("lamp", "chair", "clock"))]
missing = [n.attrs.get("src") for n in imgs if not n.attrs.get("alt", "").strip()]
print(f"{len(imgs)} product photos; without alt text: {missing or 'none'}")
sys.exit(0 if len(imgs) == 3 and not missing else 1)
