"""Hidden check: the table has real header cells, so a screen reader can say which column a value belongs to."""
import os, sys
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from _page import load
root, html, css, js = load()
tables = [n for n in root.walk() if n.tag == "table"]
if not tables: print("no table found" + (" (built in script)" if "createElement" in js and "table" in js else "")); sys.exit(1)
t = tables[0]; ths = [n for n in t.walk() if n.tag == "th"]
cols = [n for n in ths if n.attrs.get("scope") == "col" or any(a.tag == "thead" for a in n.ancestors())]
rows = [n for n in ths if n.attrs.get("scope") == "row"]
caption = any(n.tag == "caption" for n in t.walk()) or bool(t.attrs.get("aria-label") or t.attrs.get("aria-labelledby"))
print(f"column headers as th: {len(cols)} (want 3); row headers (plan names) as th scope=row: {len(rows)}; caption or label: {caption}")
sys.exit(0 if len(cols) >= 3 else 1)
