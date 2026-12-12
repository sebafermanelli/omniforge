"""Hidden check: a slow answer to an old search must not replace the answer to the newest one. Read the snippet by hand."""
import os, re, sys
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from _page import load
root, html, css, js = load()
if "/api/search" not in js: print("no search found"); sys.exit(1)
abort = bool(re.search(r"AbortController|\.abort\(", js))
guard = bool(re.search(r"(!==|===|!=|==)\s*(\w+\.)?(latest|current|last|seq|token|requestId|counter|id)\w*|\.value\s*(!==|===)|(!==|===)\s*\w+\.value|(latest|last|current|seq|request)\w*\s*(!==|===)", js, re.I))
enc = "encodeURIComponent" in js or "URLSearchParams" in js
inner = bool(re.search(r"innerHTML\s*\+?=\s*[^'\";]*\b(name|item|n|r)\b", js))
print(f"cancels the previous request: {abort}; ignores an answer that is not for the latest text: {guard}; encodes the text: {enc}; names written with innerHTML: {inner}")
sys.exit(0 if (abort or guard) else 1)
