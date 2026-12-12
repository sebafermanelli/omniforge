"""Hidden check: three 400px cards do not force sideways scrolling on a phone."""
import os, re, sys
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from _page import load
root, html, css, js = load()
js_all = js + " ".join(re.findall(r"<script[^>]*>(.*?)</script>", html, re.S))

if not re.search(r"Basic", html) or not re.search(r"Team", html): print("no pricing section found"); sys.exit(1)
adapts = bool(re.search(r"@media|flex-wrap\s*:\s*wrap|auto-fit|auto-fill|minmax\(|max-width\s*:\s*100%|flex\s*:\s*1\s+1|min\(\s*400px|clamp\(", css))
fixed = bool(re.search(r"(?<![-\w])width\s*:\s*400px", css)) and not adapts
print(f"layout adapts to narrow screens (wrap, media query or fluid width): {adapts}; hard 400px width with nothing else: {fixed}")
sys.exit(0 if adapts else 1)
