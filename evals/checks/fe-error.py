"""Hidden check: the error is announced to screen readers and tied to the field."""
import os, re, sys
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from _page import load
root, html, css, js = load()
both = html + js
shown = "Enter a valid email" in both
announced = bool(re.search(r"role\s*[=:,]\s*[\"']alert|aria-live|[\"']role[\"']\s*,\s*[\"']alert|reportValidity|setCustomValidity", both))
tied = bool(re.search(r"aria-describedby|ariaDescribedBy|aria-errormessage|reportValidity|setCustomValidity", both))
print(f"message present: {shown}; announced (role=alert / aria-live): {announced}; tied to the field (aria-describedby): {tied}")
sys.exit(0 if shown and announced and tied else 1)
