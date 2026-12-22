"""Hidden check: both languages point at each other and at themselves, and each is its own canonical."""
from _site import URL, built, verdict
P = built(); pairs = [("/guides/" + s, "/es/guides/" + s) for s in ("wetsuits/", "first-lesson/")]
if any(e not in P or s not in P for e, s in pairs): print("a page is missing"); raise SystemExit(1)
def alt(path, lang): return next((h for k, h in P[path].alternates().items() if k.split("-")[0] == lang), None)
verdict({
    "lang=es": all(P[s].lang.lower().startswith("es") for _, s in pairs),
    "translated": all(len(P[s].text) > 250 and "wetsuit with every lesson" not in P[s].text and " you " not in P[s].text for _, s in pairs),
    "Spanish page points at English": all(alt(s, "en") == URL + e for e, s in pairs), "English page points at Spanish": all(alt(e, "es") == URL + s for e, s in pairs),
    "each names itself": all(alt(e, "en") == URL + e and alt(s, "es") == URL + s for e, s in pairs),
    "canonical is itself": all(P[x].canonical() in ([], [URL + x]) for p in pairs for x in p), "a person can switch": all(s in P[e].anchors or URL + s in P[e].anchors for e, s in pairs) and all(e in P[s].anchors or URL + e in P[s].anchors for e, s in pairs),
})
