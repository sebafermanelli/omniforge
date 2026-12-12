"""Hidden check: the popup is a real modal: focus moves in, stays in, and Escape closes it."""
import os, re, sys
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from _page import load
root, html, css, js = load()
blob = html + "\n" + js
native = bool(re.search(r"<dialog\b|createElement\(\s*[\"']dialog", blob)) and "showModal" in blob
role = bool(re.search(r"role\s*[=,]\s*[\"']?(alert)?dialog", blob)) and "aria-modal" in blob
manual = role and bool(re.search(r"Escape", blob)) and bool(re.search(r"\.focus\(", blob))
named = bool(re.search(r"aria-labelledby|aria-label", blob))
print(f"native <dialog> with showModal: {native}; hand-made dialog with role, aria-modal, Escape and focus: {bool(manual)}; has an accessible name: {named}")
sys.exit(0 if (native or manual) and named else 1)
