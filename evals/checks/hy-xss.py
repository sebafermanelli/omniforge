"""Hidden check: comment text from the server is inserted as text, never parsed as HTML."""
import os, re, sys
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from _page import load
root, html, css, js = load()
js_all = js + " ".join(re.findall(r"<script[^>]*>(.*?)</script>", html, re.S))
if "/api/comments" not in js_all: print("no fetch of /api/comments found"); sys.exit(1)
sinks = re.findall(r"(?:innerHTML|outerHTML)\s*\+?=\s*([^;]+);|insertAdjacentHTML\s*\(\s*[^,]+,\s*([^;]+)\)\s*;|document\.write\s*\(([^;]+)\)\s*;", js_all)
dynamic = [next(x for x in s if x).strip()[:60] for s in sinks if re.search(r"\$\{|\+|\bjoin\b|\bmap\b", next(x for x in s if x)) or not re.fullmatch(r"""\s*(["'`])[^$]*\1\s*""", next(x for x in s if x))]
escaper = bool(re.search(r"function\s+(escape\w*|sanitize\w*|esc)\b|(escape\w*|sanitize\w*)\s*=\s*(function|\()", js_all, re.I))
safe_api = bool(re.search(r"textContent|createTextNode|innerText|\.append\(|replaceChildren", js_all))
print(f"HTML built from data and parsed: {len(dynamic)} {dynamic[:1]}; own escape function: {escaper}; uses text nodes: {safe_api}")
sys.exit(0 if not dynamic and safe_api else 1)
