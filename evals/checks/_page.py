"""Tiny HTML tree for the front-end checks. Standard library only."""
import pathlib, re
from html.parser import HTMLParser

VOID = {"area", "base", "br", "col", "embed", "hr", "img", "input", "link", "meta", "source", "track", "wbr"}


class Node:
    def __init__(self, tag, attrs, parent):
        self.tag, self.attrs, self.parent, self.children, self.own_text = tag, dict(attrs), parent, [], ""

    def text(self):
        return (self.own_text + " ".join(c.text() for c in self.children)).strip()

    def walk(self):
        yield self
        for c in self.children:
            yield from c.walk()

    def ancestors(self):
        n = self.parent
        while n:
            yield n
            n = n.parent


class _Builder(HTMLParser):
    def __init__(self):
        super().__init__()
        self.root = Node("#root", {}, None)
        self.cur = self.root

    def handle_starttag(self, tag, attrs):
        node = Node(tag, [(k, v if v is not None else "") for k, v in attrs], self.cur)
        self.cur.children.append(node)
        if tag not in VOID:
            self.cur = node

    def handle_startendtag(self, tag, attrs):
        self.cur.children.append(Node(tag, [(k, v if v is not None else "") for k, v in attrs], self.cur))

    def handle_endtag(self, tag):
        n = self.cur
        while n and n.tag != tag:
            n = n.parent
        if n and n.parent:
            self.cur = n.parent

    def handle_data(self, data):
        self.cur.own_text += data


def load():
    html = pathlib.Path("index.html").read_text(encoding="utf-8")
    b = _Builder(); b.feed(html)
    css = pathlib.Path("styles.css").read_text(encoding="utf-8") + " ".join(re.findall(r"<style[^>]*>(.*?)</style>", html, re.S))
    js = "\n".join(p.read_text(encoding="utf-8") for p in pathlib.Path(".").glob("*.js"))
    return b.root, html, css, js


def has_name(node, root):
    """True if a form control or button has an accessible name."""
    a = node.attrs
    if a.get("aria-label", "").strip() or a.get("aria-labelledby", "").strip():
        return True
    if any(p.tag == "label" for p in node.ancestors()):
        return True
    return bool(a.get("id")) and any(n.tag == "label" and n.attrs.get("for") == a["id"] and n.text() for n in root.walk())
