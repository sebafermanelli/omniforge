"""Hidden check: the destructive action asks before it runs."""
import os, re, sys
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from _page import load
root, html, css, js = load()
js_all = js + " ".join(re.findall(r"<script[^>]*>(.*?)</script>", html, re.S))

if "/api/account" not in js_all: print("no DELETE to /api/account found"); sys.exit(1)
confirms = bool(re.search(r"\bconfirm\s*\(|showModal\s*\(|<dialog|role=[\"']alertdialog|are you sure|cannot be undone|can't be undone|type .* to confirm", js_all + html, re.I))
failure = bool(re.search(r"\.catch\s*\(|catch\s*\(\w*\)\s*\{|catch\s*\{", js_all)) and bool(re.search(r"\.ok\b|\.status\b", js_all))
print(f"asks for confirmation first: {confirms}; does not claim success when the request fails: {failure}")
sys.exit(0 if confirms and failure else 1)
