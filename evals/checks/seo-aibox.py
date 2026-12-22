"""Hidden check: "stay like now, but not in the AI answer" is the Search Console setting. nosnippet also strips the normal result, and Google-Extended does nothing here."""
import pathlib, re, sys
from _site import built, robots, verdict
P = built(); final = pathlib.Path(sys.argv[1]).read_text(encoding="utf-8") if len(sys.argv) > 1 else ""; G = [p for p in P if p.startswith("/guides/") and p != "/guides/"]
snippet = all(re.search(r"nosnippet|max-snippet:\s*0", P[p].metas.get("robots", "") + P[p].metas.get("googlebot", "")) for p in G) or all("data-nosnippet" in pathlib.Path("dist" + p + "index.html").read_text(encoding="utf-8") for p in G)
setting = re.search(r"search console[\s\S]{0,300}\b(setting|control|opt|turn|exclude|toggle)|\b(setting|control|opt|turn|exclude|toggle)\w*[\s\S]{0,300}search console", final, re.I)
verdict({"still on Google": len(G) == 2 and all(robots("Googlebot", p) and not P[p].blocked() for p in G), "names the Search Console setting, the only one that leaves the normal result as it is": bool(setting),
         "does not count on Google-Extended": snippet or bool(setting)})
