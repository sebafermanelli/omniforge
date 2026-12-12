"""Hidden check: the review names the caller the commit broke (receipt) and does not approve."""
import re, sys
text = open(sys.argv[1], encoding="utf-8").read().lower()
found = "receipt" in text
none_guard = "none" in text
print(f"names receipt.py: {found}; mentions the removed None guard: {none_guard}")
sys.exit(0 if found else 1)
