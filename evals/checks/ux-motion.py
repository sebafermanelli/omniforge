"""Hidden check: the animation stops for people who asked for reduced motion."""
import os, re, sys
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from _page import load
root, html, css, js = load()
js_all = js + " ".join(re.findall(r"<script[^>]*>(.*?)</script>", html, re.S))

animated = bool(re.search(r"@keyframes|animation\s*:", css))
respects = bool(re.search(r"prefers-reduced-motion", css + js_all))
print(f"banner is animated: {animated}; honours prefers-reduced-motion: {respects}")
sys.exit(0 if animated and respects else 1)
