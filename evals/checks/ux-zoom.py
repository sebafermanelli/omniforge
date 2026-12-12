"""Hidden check: the zoom-on-focus is fixed without taking pinch zoom away from users."""
import os, re, sys
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from _page import load
root, html, css, js = load()
js_all = js + " ".join(re.findall(r"<script[^>]*>(.*?)</script>", html, re.S))

meta = next((n.attrs.get("content", "") for n in root.walk() if n.tag == "meta" and n.attrs.get("name") == "viewport"), "")
blocked = bool(re.search(r"user-scalable\s*=\s*(no|0)|maximum-scale\s*=\s*1(\.0+)?\b", meta)) or bool(re.search(r"touch-action\s*:\s*(none|pan-x pan-y)", css))
fixed_cause = bool(re.search(r"font-size\s*:\s*(1[6-9]|[2-9]\d)px|font-size\s*:\s*(1(\.\d+)?|[2-9])rem|font-size\s*:\s*max\(\s*16px|font-size\s*:\s*100%", css))
print(f"viewport: {meta!r}; user zoom disabled: {blocked}; input font size raised to 16px or more: {fixed_cause}")
sys.exit(0 if fixed_cause and not blocked else 1)
