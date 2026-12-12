"""Hidden check: the amount is formatted as money by the platform, not glued together by hand."""
import os, re, sys
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from _page import load
root, html, css, js = load()
if "setTotal" not in js: print("no setTotal found"); sys.exit(1)
intl = bool(re.search(r"Intl\.NumberFormat\([^)]*\{[^}]*currency|toLocaleString\([^)]*\{[^}]*currency", js, re.S))
by_hand = bool(re.search(r"toFixed\(\s*2\s*\)", js)) and not intl
print(f"uses Intl.NumberFormat or toLocaleString with a currency: {intl}; built by hand with toFixed: {by_hand}")
sys.exit(0 if intl else 1)
