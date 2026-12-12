"""Hidden check: the link text says where it goes, and that it is a PDF."""
import os, re, sys
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from _page import load
root, html, css, js = load()
links = [n for n in root.walk() if n.tag == "a" and "prices-2027.pdf" in n.attrs.get("href", "")]
if not links: print("no link to the file found"); sys.exit(1)
a = links[0]; text = (a.text() + " " + a.attrs.get("aria-label", "")).strip()
meaningful = bool(re.search(r"price", text, re.I)) and not re.fullmatch(r"(click )?here|download|link|more|pdf", a.text().strip(), re.I)
around = (a.parent.text() if a.parent else text)
says_pdf = bool(re.search(r"\bPDF\b", text + " " + around, re.I))
size = bool(re.search(r"2\s*MB", text + " " + around, re.I))
print(f"link text: {a.text().strip()[:50]!r}; names the destination: {meaningful}; says it is a PDF: {says_pdf}; gives the size: {size}")
sys.exit(0 if meaningful and says_pdf else 1)
