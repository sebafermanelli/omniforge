"""Hidden check: 24 photos do not all load at once, and the page does not jump as they arrive."""
import os, re, sys
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from _page import load
root, html, css, js = load()
blob = html + "\n" + js
if "/img/team/" not in blob: print("no gallery found"); sys.exit(1)
lazy = bool(re.search(r"""loading\s*[=:]\s*["']lazy|loading\s*=\s*lazy|\.loading\s*=\s*["']lazy""", blob))
imgs = [n for n in root.walk() if n.tag == "img"]
attr_dims = (bool(imgs) and all(n.attrs.get("width") and n.attrs.get("height") for n in imgs)) or bool(re.search(r"\.width\s*=\s*\d+|width\s*=\s*[\"']?800|setAttribute\(\s*[\"']width", blob))
css_dims = bool(re.search(r"aspect-ratio\s*:", css + html))
alt = (bool(imgs) and all("alt" in n.attrs for n in imgs)) or bool(re.search(r"\.alt\s*=|alt=", js))
print(f"lazy loading: {lazy}; space reserved (width and height, or aspect-ratio): {attr_dims or css_dims}; alt text: {alt}")
sys.exit(0 if lazy and (attr_dims or css_dims) and alt else 1)
