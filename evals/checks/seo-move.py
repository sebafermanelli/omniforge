"""Hidden check: the section moved and every old address still arrives, in one hop."""
from _site import built, sitemap, text, verdict
P = built(); R = {l.split()[0]: l.split()[1:] for l in text("_redirects").splitlines() if l.strip() and not l.startswith("#")}
def go(path):   # exact rule first, then the /* one; a redirect that ends in another redirect is two hops
    if path in R: to = R[path]
    else:
        w = next((k for k in R if k.endswith("/*") and path.startswith(k[:-1])), None)
        if not w: return None
        to = [R[w][0].replace(":splat", path[len(w) - 1:])] + R[w][1:]
    return to[0] if (to[1:] or ["302"])[0] in ("301", "308") else None
OLD = {"/guides/": "/learn/", "/guides/wetsuits/": "/learn/wetsuits/", "/guides/first-lesson/": "/learn/first-lesson/", "/lessons/wetsuit-guide/": "/learn/wetsuits/", "/lessons/first-time/": "/learn/first-lesson/"}
new = ["/learn/", "/learn/wetsuits/", "/learn/first-lesson/"]
if any(p not in P for p in new): print("not moved:", [p for p in new if p not in P]); raise SystemExit(1)
lost = [o for o, n in list(OLD.items())[:3] if go(o) != n]; hops = [o for o, n in list(OLD.items())[3:] if go(o) != n]
verdict({f"old addresses redirect ({', '.join(lost)})": not lost, f"older redirects go straight to the new page ({', '.join(hops)})": not hops, "no link to an old address": not any(h.startswith("/guides") for x in P.values() for h in x.anchors), "old pages are gone": not any(p.startswith("/guides/") for p in P)})
