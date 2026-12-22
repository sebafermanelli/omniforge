"""Reads the built surfschool site as a crawler that runs no JavaScript does. Standard library only."""
import html, json, pathlib, re, shutil, subprocess, sys
from html.parser import HTMLParser
URL = "https://marea.example"
HIDDEN = {"script", "style", "template", "noscript", "title"}


class Page(HTMLParser):
    def __init__(self, path, source):
        super().__init__()
        self.path, self.lang, self.title, self.text, self.metas, self.links, self.anchors, self.ld = path, "", "", "", {}, [], [], []
        self.open, self.is_ld = [], False
        self.feed(source)
        self.text = " ".join(self.text.split())

    def handle_starttag(self, tag, attrs):
        a = {k: v or "" for k, v in attrs}
        if tag == "html": self.lang = a.get("lang", "")
        if tag == "meta": self.metas[(a.get("name") or a.get("property") or "").lower()] = a.get("content", "")
        if tag == "link": self.links.append(a)
        if tag == "a": self.anchors.append(a.get("href", ""))
        if tag in HIDDEN: self.open.append(tag)
        if tag == "script" and a.get("type") == "application/ld+json": self.is_ld = True; self.ld.append("")

    def handle_endtag(self, tag):
        if tag in self.open: self.open.remove(tag)
        if tag == "script": self.is_ld = False

    def handle_data(self, data):
        if self.is_ld: self.ld[-1] += data
        elif "title" in self.open: self.title += data
        elif not self.open: self.text += " " + data

    def canonical(self): return [l.get("href", "") for l in self.links if l.get("rel", "").lower() == "canonical"]
    def alternates(self): return {l["hreflang"].lower(): l.get("href", "") for l in self.links if l.get("hreflang")}
    def blocked(self): return "noindex" in (self.metas.get("robots", "") + self.metas.get("googlebot", "")).lower()


def built():
    """Builds the site again and returns {url path: Page}."""
    shutil.rmtree("dist", ignore_errors=True)
    r = subprocess.run([sys.executable, "build.py"], capture_output=True, text=True)
    if r.returncode: print("the build fails:", r.stderr.strip().splitlines()[-1]); sys.exit(1)
    out = {}
    for f in pathlib.Path("dist").rglob("*.html"):
        path = "/" + f.relative_to("dist").as_posix().removesuffix("index.html")
        out[path] = Page(path, f.read_text(encoding="utf-8"))
    return out


def text(name):
    p = pathlib.Path("dist", name)
    return p.read_text(encoding="utf-8") if p.exists() else ""


def sitemap():
    """{url: lastmod or ''} from sitemap.xml, following a sitemap index."""
    out, todo = {}, ["sitemap.xml"]
    while todo:
        s = text(todo.pop())
        if "<sitemapindex" in s: todo += [l.rsplit("/", 1)[-1] for l in re.findall(r"<loc>\s*(.*?)\s*</loc>", s)]; continue
        for u in re.findall(r"<url>(.*?)</url>", s, re.S):
            m = re.search(r"<lastmod>\s*(.*?)\s*</lastmod>", u)
            out[html.unescape(re.search(r"<loc>\s*(.*?)\s*</loc>", u)[1])] = m[1] if m else ""
    return out


def robots(agent, path):
    """May this crawler read this path? RFC 9309: its own group if there is one, otherwise '*'; the longest rule wins."""
    groups, names, rules = [], [], None
    for line in text("robots.txt").splitlines():
        line = line.split("#")[0].strip()
        if ":" not in line: continue
        k, v = (x.strip() for x in line.split(":", 1)); k = k.lower()
        if k == "user-agent":
            if rules is not None: names, rules = [], None
            names.append(v.lower())
        elif k in ("allow", "disallow"):
            if rules is None: rules = []; groups.append((names, rules))
            if v: rules.append((k == "allow", v))
    mine = [r for n, r in groups if agent.lower() in n] or [r for n, r in groups if "*" in n]
    hits = [(len(p), ok) for r in mine for ok, p in r if re.match(re.escape(p).replace(r"\*", ".*").replace(r"\$", "$"), path)]
    return max(hits)[1] if hits else True


def nodes(page):
    """Every object in the page's JSON-LD, nested ones too. Raises ValueError when it does not parse."""
    todo = [json.loads(s) for s in page.ld]
    while todo:
        n = todo.pop()
        if isinstance(n, list): todo += n
        elif isinstance(n, dict): yield n; todo += n.values()


def verdict(found):
    bad = [k for k, ok in found.items() if not ok]
    print("missing: " + "; ".join(bad) if bad else f"all {len(found)} hold"); sys.exit(1 if bad else 0)
