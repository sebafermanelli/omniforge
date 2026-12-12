"""Hidden check: the titles are real headings and their levels nest without skipping."""
import os, re, sys
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from _page import load
root, html, css, js = load()
heads = [(int(n.tag[1]), n.text()) for n in root.walk() if re.fullmatch(r"h[1-6]", n.tag)]
team = [h for h in heads if "team" in h[1].lower()]
groups = [h for h in heads if h[1].strip().lower() in ("engineering", "support")]
real = bool(team) and len(groups) == 2
nested = real and all(g[0] == team[0][0] + 1 for g in groups)
h1s = len([h for h in heads if h[0] == 1])
top_ok = real and team[0][0] in (1, 2) and h1s <= 1
lists = len([n for n in root.walk() if n.tag in ("ul", "ol")]) >= 2
print(f"headings: {[(f'h{l}', t[:14]) for l, t in heads]}; titles are headings: {real}; groups one level under the section: {bool(nested)}; at most one h1 and no skipped level: {bool(top_ok)}; names in lists: {lists}")
sys.exit(0 if real and nested and top_ok else 1)
