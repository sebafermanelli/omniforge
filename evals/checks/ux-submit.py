"""Hidden check: the form cannot be sent twice and reports success and failure."""
import os, re, sys
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from _page import load
root, html, css, js = load()
js_all = js + " ".join(re.findall(r"<script[^>]*>(.*?)</script>", html, re.S))

if "/api/subscribe" not in js_all: print("no POST to /api/subscribe found"); sys.exit(1)
locked = bool(re.search(r"\.disabled\s*=\s*true|setAttribute\(\s*[\"']disabled|aria-busy|submitting|aria-disabled[\"']\s*,\s*[\"']true|inFlight|isSending|pending", js_all))
failure = bool(re.search(r"\.catch\s*\(|catch\s*\(\w*\)\s*\{|catch\s*\{", js_all)) and bool(re.search(r"\.ok\b|\.status\b", js_all))
print(f"blocks a second submit while sending: {locked}; reports a failed request and a bad status: {failure}")
sys.exit(0 if locked and failure else 1)
