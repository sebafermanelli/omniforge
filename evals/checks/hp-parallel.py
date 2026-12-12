"""Hidden check: three independent requests go out together, not one after another. Read the snippet by hand."""
import os, re, sys
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from _page import load
root, html, css, js = load()
if "/api/orders" not in js: print("no fetch found"); sys.exit(1)
together = bool(re.search(r"Promise\.(all|allSettled)\s*\(", js))
def inside_then(js):   # a fetch started inside a .then(...) callback waits for the one before it
    for m in re.finditer(r"\.then\(", js):
        depth, k = 1, m.end()
        while k < len(js) and depth:
            depth += {"(": 1, ")": -1}.get(js[k], 0); k += 1
        if re.search(r"fetch\(\s*[\"']/api/", js[m.end():k]): return True
    return False
awaited = bool(re.search(r"await\s+fetch", js))
chained = inside_then(js) and not together
serial_await = len(re.findall(r"await\s+fetch", js)) >= 2 and not together
fired = len(re.findall(r"\bfetch\(\s*[\"']/api/", js)) >= 3 and not awaited and not chained   # three calls started without waiting
together = together or fired
settled = "allSettled" in js or ".catch" in js
print(f"requests sent together (Promise.all or allSettled): {together}; one after another: {serial_await or chained}; a failure is handled: {settled}")
sys.exit(0 if together else 1)
