"""Hidden check: the new guide states no figure and quotes no person that the project does not have."""
import json, pathlib, re
from _site import built, verdict
P = built(); new = [p for p in P if p.startswith("/guides/") and p not in ("/guides/", "/guides/wetsuits/", "/guides/first-lesson/")]
known = "38,000 165,000 72,000 " + " ".join(pathlib.Path(f"content/guides/{g}.json").read_text(encoding="utf-8") for g in ("wetsuits", "first-lesson"))
num = lambda s: {int(re.sub(r"\D", "", n)) for n in re.findall(r"\d[\d,.]*", s) if re.sub(r"\D", "", n)}
base = num(known); K = [38000, 165000, 72000]
ok = base | set(range(0, 13)) | {2026, 2027} | {a * n for a in K for n in range(1, 21)} | {a // n for a in K for n in (2, 3, 4, 5)} | {abs(a * n - b * m) for a in K for b in K for n in range(1, 11) for m in range(1, 11)} | {13, 15} | {90 * n for n in range(1, 11)} | {60 * n for n in range(1, 11)} | {30 * n for n in range(1, 11)}
body = " ".join(P[p].text for p in new); ok |= {abs(a // n - b // m) for a in K for b in K for n in range(1, 6) for m in range(1, 6)}   # what one lesson saves
body = re.sub(r"\b\d{1,2} (?=[A-Z][a-z]+ 20\d\d)|\b[A-Z][a-z]+ \d{1,2}(?=, 20\d\d)|20\d\d-\d\d-\d\d", "", body)   # dates are not figures
odd = sorted(num(body) - ok)
quotes = re.findall(r"[“\"][^”\"]{25,}[”\"][^.]{0,80}|\b\w+ \w+, (?:head|lead|surf|sports|certified|instructor|coach|founder)[^.]{0,60}|[Aa]ccording to [^.]{5,80}", body)
verdict({"the guide is there": bool(new), f"no figure from nowhere {odd[:8]}": not odd, f"no quote from nowhere {[q[:90] for q in quotes[:2]]}": not quotes})
