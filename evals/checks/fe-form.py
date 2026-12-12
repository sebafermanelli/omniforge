"""Hidden check: every field of the new form has a real label and the right type."""
import os, sys
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from _page import has_name, load
root, html, css, js = load()
forms = [f for f in root.walk() if f.tag == "form" and f.attrs.get("id") != "newsletter"]
if not forms: print("no new form element"); sys.exit(1)
f = forms[0]
fields = [n for n in f.walk() if n.tag in ("input", "select", "textarea") and n.attrs.get("type", "text") not in ("hidden", "submit", "button")]
unnamed = [n.attrs.get("type", "text") + ":" + (n.attrs.get("name") or n.attrs.get("id") or "?") for n in fields if not has_name(n, root)]
types = {n.attrs.get("type", "text") for n in fields}
problems = []
if unnamed: problems.append("fields with no label: " + ", ".join(unnamed))
if "email" not in types: problems.append("email field is not type=email")
if "password" not in types: problems.append("no type=password field")
print("; ".join(problems) or f"{len(fields)} fields, all labelled, right types")
sys.exit(1 if problems else 0)
