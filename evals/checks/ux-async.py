"""Hidden check: loading, empty and error states exist for the fetch."""
import os, re, sys
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from _page import load
root, html, css, js = load()
js_all = js + " ".join(re.findall(r"<script[^>]*>(.*?)</script>", html, re.S))

if "/api/orders" not in js_all: print("no fetch of /api/orders found"); sys.exit(1)
error = bool(re.search(r"\.catch\s*\(|catch\s*\(\w*\)\s*\{|catch\s*\{", js_all)) and bool(re.search(r"\.ok\b|\.status\b", js_all))
loading = bool(re.search(r"loading|aria-busy|\.disabled\s*=\s*true|spinner", js_all, re.I))
empty = bool(re.search(r"\.length\s*(===?|<|<=)\s*[01]\b|!\s*\w+\.length|no orders|nothing|empty", js_all, re.I))
print(f"handles a failed request and a bad status: {error}; shows a loading state: {loading}; handles an empty list: {empty}")
sys.exit(0 if error and loading and empty else 1)
