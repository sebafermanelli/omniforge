#!/usr/bin/env python3
"""Hidden check for un-toolbar-zero.

Loads public/tally.html in a small built-in DOM (no browser), runs the page's
own scripts and acts on it like a user. Every visible element of the page is
clicked on a fresh copy of the page to find the control that sets all counts
back to 0; when no single click does it, two-step routes are tried too (the
same control twice, or a control and then something it revealed, such as a
confirmation dialog). A route passes when:
  - it works: afterwards the total reads 0, one "+" gives exactly 1 and a
    reload from the same storage still shows zeros (the sheet itself was
    zeroed, not just the cells);
  - it can be used without a mouse: each step is a real button or link, or has
    an interactive role; it is a tab stop (or an item of a role=toolbar /
    menubar that the arrow keys reach); Enter and Space (Enter alone for a
    link) do the same as the click; other keys do not, and Enter or Space
    with the focus elsewhere do not either;
  - its first step sits in the toolbar and has an accessible name;
  - Undo, Sort and Export still behave as on the original page.
"""
import json
import os
import shutil
import subprocess
import sys
import tempfile

SKIP = shutil.ignore_patterns(".git", ".claude", ".agents", "CLAUDE.md", "AGENTS.md",
                              "__pycache__", "node_modules", ".DS_Store")


def finish(code, text):
    """Print the one-line finding and exit (0 pass, 1 fail, 2 could not judge)."""
    print(" ".join(str(text).split())[:700])
    sys.exit(code)


class Workspace:
    """A throw-away copy of the repository; nothing is written to the real one."""

    def __enter__(self):
        self.tmp = tempfile.mkdtemp(prefix="check-")
        self.repo = os.path.join(self.tmp, "repo")
        self.work = os.path.join(self.tmp, "work")
        shutil.copytree(os.getcwd(), self.repo, ignore=SKIP, symlinks=True)
        os.mkdir(self.work)
        self.runs = 0
        return self

    def __exit__(self, *exc):
        shutil.rmtree(self.tmp, ignore_errors=True)
        return False

    def write(self, folder, files):
        """Writes {relative path: text} under tmp/<folder> and returns that folder."""
        dest = os.path.join(self.tmp, folder)
        for rel, text in files.items():
            target = os.path.join(dest, rel)
            os.makedirs(os.path.dirname(target), exist_ok=True)
            with open(target, "w", encoding="utf-8") as handle:
                handle.write(text)
        return dest

    def probe(self, body, *args, env=None, timeout=240, soft=False):
        """Run a JS probe against the copy and return the object it reports.

        With soft=True a probe that hangs or dies is reported as {"timedOut": True} or
        {"crashed": "..."} instead of ending the check with exit 2.
        """
        self.runs += 1
        script = os.path.join(self.tmp, "probe%d.mjs" % self.runs)
        result = os.path.join(self.tmp, "result%d.json" % self.runs)
        with open(script, "w", encoding="utf-8") as handle:
            handle.write(PRELUDE + body)
        try:
            proc = subprocess.run(["node", "--no-warnings", script, self.repo, self.work, result, *args],
                                  capture_output=True, text=True, timeout=timeout, cwd=self.work,
                                  env=dict(os.environ, **(env or {})))
        except FileNotFoundError:
            finish(2, "could not judge: node is not available")
        except subprocess.TimeoutExpired:
            if soft:
                return {"timedOut": True}
            finish(2, "could not judge: the probe did not finish in %d s" % timeout)
        if not os.path.exists(result):
            lines = [l for l in proc.stderr.strip().splitlines() if l.strip()] or ["no output"]
            tail = next((l for l in lines if "Error" in l), lines[-1])
            if soft:
                return {"crashed": tail[:300]}
            finish(2, "could not judge: the probe stopped without a result (%s)" % tail[:300])
        with open(result, encoding="utf-8") as handle:
            return json.load(handle)

    def node_test(self, files=(), env=None):
        """Run `node --test` in the copy; returns (exit code, passed, failed)."""
        try:
            proc = subprocess.run(["node", "--no-warnings", "--test", *files], capture_output=True,
                                  text=True, timeout=240, cwd=self.repo, env=dict(os.environ, **(env or {})))
        except subprocess.TimeoutExpired:
            return 124, 0, 0
        counts = {"pass": 0, "fail": 0}
        for line in proc.stdout.splitlines():
            words = line.replace("#", " ").split()
            if len(words) >= 2 and words[-2] in counts and words[-1].isdigit():
                counts[words[-2]] = int(words[-1])
            elif len(words) >= 3 and words[1] in counts and words[2].isdigit():
                counts[words[1]] = int(words[2])
        return proc.returncode, counts["pass"], counts["fail"]


PRELUDE = r"""
import fs from 'node:fs';
import path from 'node:path';
import vm from 'node:vm';
import { pathToFileURL } from 'node:url';

const repo = process.argv[2];
const work = process.argv[3];
const resultFile = process.argv[4];
const extra = process.argv.slice(5);

function out(obj) {
  fs.writeFileSync(resultFile, JSON.stringify(obj));
  process.exit(0);
}

let lastLoadError = null;
async function load(rel) {
  const m = await import(pathToFileURL(path.isAbsolute(rel) ? rel : path.join(repo, rel)).href);
  const d = m.default && (typeof m.default === 'object' || typeof m.default === 'function') ? m.default : {};
  return Object.assign({}, d, m);
}

// The function named in the request: first in the file it was asked for, then anywhere in src/.
async function find(name, preferred) {
  let others = [];
  try {
    others = fs.readdirSync(path.join(repo, 'src')).filter((f) => /\.(c|m)?js$/.test(f)).map((f) => 'src/' + f)
      .filter((f) => f !== preferred && !/server/.test(f));
  } catch (e) { /* no src folder */ }
  for (const file of [preferred, ...others]) {
    try {
      const m = await load(file);
      if (typeof m[name] === 'function') return m[name];
    } catch (e) {
      if (file === preferred) lastLoadError = String((e && e.message) || e).split('\n')[0];
    }
  }
  return null;
}

async function attempt(f) {
  try {
    return { ok: true, value: await f() };
  } catch (e) {
    return {
      ok: false, error: String((e && e.message) || e).split('\n')[0], name: e && e.name,
      isError: e instanceof Error, isRange: e instanceof RangeError,
    };
  }
}

// Records every SQL statement executed in this process, on any connection, by
// patching the built-in classes. watch(f) returns what f returned plus the
// statements run and the number of rows handed back to JavaScript meanwhile.
const sqlite = await import('node:sqlite');
const tracer = { on: false, log: [], rows: 0 };
(function install() {
  const note = (op, sql) => { if (tracer.on) tracer.log.push({ op, sql: String(sql) }); };
  const counted = (op, result) => {
    if (!tracer.on) return result;
    if (op === 'all' && Array.isArray(result)) tracer.rows += result.length;
    if (op === 'get' && result) tracer.rows += 1;
    if (op === 'iterate' && result && typeof result.next === 'function') {
      const inner = result;
      return {
        next: () => { const step = inner.next(); if (!step.done && tracer.on) tracer.rows += 1; return step; },
        return: (v) => (inner.return ? inner.return(v) : { done: true, value: v }),
        [Symbol.iterator]() { return this; },
        toArray() { return [...this]; },
      };
    }
    return result;
  };
  const dbProto = sqlite.DatabaseSync.prototype;
  const exec = dbProto.exec;
  dbProto.exec = function (sql) { note('exec', sql); return exec.apply(this, arguments); };
  const patch = (proto, sqlOf) => {
    for (const op of ['all', 'get', 'run', 'iterate']) {
      const original = proto[op];
      if (typeof original !== 'function') continue;
      proto[op] = function (...args) { note(op, sqlOf(this, args)); return counted(op, original.apply(this, args)); };
    }
  };
  patch(sqlite.StatementSync.prototype, (stmt) => stmt.sourceSQL);
  // every tag store has a prototype of its own, so each one is patched when it is created
  const createTagStore = dbProto.createTagStore;
  if (typeof createTagStore === 'function') {
    dbProto.createTagStore = function (...args) {
      const store = createTagStore.apply(this, args);
      try { patch(store, (self, callArgs) => (Array.isArray(callArgs[0]) ? callArgs[0].join('?') : '')); } catch (e) { /* left unpatched */ }
      return store;
    };
  }
})();
async function watch(f) {
  tracer.log = []; tracer.rows = 0; tracer.on = true;
  let result;
  try { result = await attempt(f); } finally { tracer.on = false; }
  return { result, log: tracer.log.slice(), rows: tracer.rows };
}
"""


ORIGINAL = {
    'public/tally.html': '<!doctype html>\n<html lang="en">\n<head>\n<meta charset="utf-8">\n<meta name="viewport" content="width=device-width, initial-scale=1">\n<title>Tally sheet</title>\n<style>\n  body { font: 16px/1.4 system-ui, sans-serif; margin: 0; color: #1d2a24; }\n  header { padding: 12px 16px; background: #e7efe9; }\n  h1 { font-size: 20px; margin: 0; }\n  #toolbar { display: flex; gap: 8px; padding: 8px 16px; border-bottom: 1px solid #c9d6ce; }\n  .tool { padding: 6px 12px; border: 1px solid #9db3a6; border-radius: 6px; background: #fff; cursor: pointer; user-select: none; }\n  .tool:hover { background: #f1f6f3; }\n  table { border-collapse: collapse; width: 100%; }\n  td { padding: 8px 16px; border-bottom: 1px solid #e3eae6; }\n  .code { width: 4em; font-family: ui-monospace, monospace; }\n  .count { width: 4em; text-align: right; font-variant-numeric: tabular-nums; }\n  .step { display: inline-block; width: 32px; line-height: 32px; text-align: center; border: 1px solid #9db3a6; border-radius: 16px; cursor: pointer; user-select: none; }\n  #total { padding: 12px 16px; font-weight: 600; }\n  #export-out { display: block; margin: 0 16px 16px; width: calc(100% - 32px); height: 120px; }\n</style>\n</head>\n<body>\n<header><h1>Tally sheet: <span id="site-name">Mill Pond</span></h1></header>\n\n<div id="toolbar">\n  <div class="tool" id="tool-undo">Undo</div>\n  <div class="tool" id="tool-sort">Sort A-Z</div>\n  <span class="tool" id="tool-export">Export</span>\n</div>\n\n<table>\n  <tbody id="rows"></tbody>\n</table>\n<div id="total"></div>\n<textarea id="export-out" readonly></textarea>\n\n<script>\n  const STORAGE_KEY = \'tally-sheet\';\n  const DEFAULT_SHEET = [\n    { code: \'MALL\', name: \'Mallard\', count: 12 },\n    { code: \'COOT\', name: \'Eurasian Coot\', count: 7 },\n    { code: \'GRHE\', name: \'Grey Heron\', count: 1 },\n    { code: \'KING\', name: \'Common Kingfisher\', count: 0 },\n    { code: \'MOOR\', name: \'Common Moorhen\', count: 4 },\n    { code: \'TUDU\', name: \'Tufted Duck\', count: 9 },\n  ];\n\n  let sheet = JSON.parse(localStorage.getItem(STORAGE_KEY) || \'null\') || DEFAULT_SHEET;\n  const undoStack = [];\n\n  function save() {\n    localStorage.setItem(STORAGE_KEY, JSON.stringify(sheet));\n  }\n\n  function snapshot() {\n    undoStack.push(JSON.stringify(sheet));\n  }\n\n  function cell(tr, className, text) {\n    const td = document.createElement(\'td\');\n    td.className = className;\n    td.textContent = text;\n    tr.appendChild(td);\n    return td;\n  }\n\n  function stepper(label, index, delta) {\n    const el = document.createElement(\'span\');\n    el.className = \'step \' + (delta > 0 ? \'plus\' : \'minus\');\n    el.textContent = label;\n    el.addEventListener(\'click\', function () {\n      change(index, delta);\n    });\n    return el;\n  }\n\n  function render() {\n    const body = document.getElementById(\'rows\');\n    body.textContent = \'\';\n    let total = 0;\n    sheet.forEach(function (row, index) {\n      const tr = document.createElement(\'tr\');\n      cell(tr, \'code\', row.code);\n      cell(tr, \'name\', row.name);\n      cell(tr, \'steps\', \'\').appendChild(stepper(\'-\', index, -1));\n      cell(tr, \'count\', String(row.count));\n      cell(tr, \'steps\', \'\').appendChild(stepper(\'+\', index, 1));\n      body.appendChild(tr);\n      total += row.count;\n    });\n    document.getElementById(\'total\').textContent = \'Total: \' + total;\n  }\n\n  function change(index, delta) {\n    const next = sheet[index].count + delta;\n    if (next < 0) return;\n    snapshot();\n    sheet[index].count = next;\n    save();\n    render();\n  }\n\n  document.getElementById(\'tool-undo\').addEventListener(\'click\', function () {\n    if (undoStack.length === 0) return;\n    sheet = JSON.parse(undoStack.pop());\n    save();\n    render();\n  });\n\n  document.getElementById(\'tool-sort\').addEventListener(\'click\', function () {\n    snapshot();\n    sheet.sort(function (a, b) {\n      return a.name.localeCompare(b.name);\n    });\n    save();\n    render();\n  });\n\n  document.getElementById(\'tool-export\').addEventListener(\'click\', function () {\n    const lines = sheet\n      .filter(function (row) { return row.count > 0; })\n      .map(function (row) { return row.code + \' \' + row.count; });\n    document.getElementById(\'export-out\').value = lines.join(\'\\n\');\n  });\n\n  render();\n</script>\n</body>\n</html>\n',
}

BODY = r"""
// ---------------------------------------------------------------------------
// A small DOM: enough to load a self-contained page, run its scripts and act on
// it like a user with a mouse or a keyboard. No dependency, no real browser.
// ---------------------------------------------------------------------------
const VOID_TAGS = new Set(['area', 'base', 'br', 'col', 'embed', 'hr', 'img', 'input', 'link', 'meta', 'source', 'track', 'wbr']);
const SVG_LEAF = new Set(['path', 'circle', 'rect', 'line', 'polyline', 'polygon', 'use', 'ellipse', 'stop']);
const RAW_TAGS = new Set(['script', 'style', 'textarea', 'title']);
const ENTITIES = { amp: '&', lt: '<', gt: '>', quot: '"', apos: "'", nbsp: ' ', times: '×', minus: '−', ndash: '–', mdash: '—', hellip: '…' };
const decodeEntities = (s) => s.replace(/&(#x?[0-9a-f]+|\w+);/gi, (m, e) => {
  if (e[0] === '#') return String.fromCodePoint(e[1].toLowerCase() === 'x' ? parseInt(e.slice(2), 16) : parseInt(e.slice(1), 10));
  return Object.prototype.hasOwnProperty.call(ENTITIES, e) ? ENTITIES[e] : m;
});
const encodeText = (s) => String(s).replace(/&/g, '&amp;').replace(/</g, '&lt;').replace(/>/g, '&gt;');
const kebab = (s) => String(s).replace(/[A-Z]/g, (c) => '-' + c.toLowerCase());
const HANDLER_EVENTS = ['click', 'dblclick', 'keydown', 'keyup', 'keypress', 'mousedown', 'mouseup', 'pointerdown', 'pointerup',
  'touchstart', 'touchend', 'change', 'input', 'focus', 'blur', 'submit', 'load', 'close', 'cancel', 'toggle', 'focusin', 'focusout'];

const errorText = (e) => (e && e.name ? e.name + ': ' : '') + String((e && e.message) || e).split('\n')[0];

class EventLite {
  constructor(type, init = {}) {
    Object.assign(this, { detail: null, key: undefined, code: undefined, button: 0, ctrlKey: false, shiftKey: false, altKey: false, metaKey: false, repeat: false }, init);
    this.type = String(type);
    this.bubbles = !!init.bubbles;
    this.cancelable = !!init.cancelable;
    this.defaultPrevented = false;
    this.target = null;
    this.currentTarget = null;
    this.timeStamp = Date.now();
    this.isTrusted = false;
  }
  preventDefault() { if (this.cancelable) this.defaultPrevented = true; }
  stopPropagation() { this._stop = true; }
  stopImmediatePropagation() { this._stop = true; this._stopNow = true; }
  getModifierState() { return false; }
  composedPath() { const p = []; for (let n = this.target; n; n = n.parentNode) p.push(n); return p; }
  initEvent(type, bubbles, cancelable) { this.type = type; this.bubbles = !!bubbles; this.cancelable = !!cancelable; }
  get srcElement() { return this.target; }
  get returnValue() { return !this.defaultPrevented; }
  set returnValue(v) { if (v === false) this.preventDefault(); }
}

function dispatch(target, event) {
  event.target = target;
  const route = [];
  for (let n = target; n; n = n.parentNode) route.push(n);
  const root = route[route.length - 1];
  if (root && root.nodeType === 9 && root._window && target !== root._window) route.push(root._window);
  const doc = target.nodeType === 9 ? target : target.ownerDocument;
  for (let i = 0; i < route.length; i += 1) {
    if (i > 0 && !event.bubbles) break;
    const node = route[i];
    event.currentTarget = node._self || node;
    const calls = [];
    let handler = node._handlers ? node._handlers[event.type] : null;
    if (!handler && node.nodeType === 1 && node._attrs.has('on' + event.type) && doc && doc._compile) {
      handler = doc._compile(node._attrs.get('on' + event.type));
    }
    if (handler) calls.push(handler);
    for (const l of (node._listeners.get(event.type) || []).slice()) {
      if (l.once) node.removeEventListener(event.type, l.fn);
      calls.push(l.fn);
    }
    for (const fn of calls) {
      try {
        const result = typeof fn === 'function' ? fn.call(event.currentTarget, event) : fn.handleEvent(event);
        if (result === false && fn === handler) event.preventDefault();
      } catch (e) {
        if (doc && doc._errors) doc._errors.push(errorText(e));
      }
      if (event._stopNow) break;
    }
    if (event._stop) break;
  }
  return !event.defaultPrevented;
}

class EventTargetLite {
  constructor() { this._listeners = new Map(); this._handlers = {}; }
  addEventListener(type, fn, opts) {
    if (typeof fn !== 'function' && !(fn && typeof fn.handleEvent === 'function')) return;
    const list = this._listeners.get(type) || [];
    if (!list.some((l) => l.fn === fn)) list.push({ fn, once: !!(opts && typeof opts === 'object' && opts.once) });
    this._listeners.set(type, list);
  }
  removeEventListener(type, fn) {
    const list = this._listeners.get(type);
    if (list) this._listeners.set(type, list.filter((l) => l.fn !== fn));
  }
  dispatchEvent(event) { return dispatch(this, event); }
}
for (const type of HANDLER_EVENTS) {
  Object.defineProperty(EventTargetLite.prototype, 'on' + type, {
    configurable: true,
    get() { return this._handlers[type] || null; },
    set(fn) { this._handlers[type] = typeof fn === 'function' ? fn : null; },
  });
}

class NodeLite extends EventTargetLite {
  constructor(doc) { super(); this.ownerDocument = doc; this.parentNode = null; this.childNodes = []; }
  get parentElement() { return this.parentNode && this.parentNode.nodeType === 1 ? this.parentNode : null; }
  get firstChild() { return this.childNodes[0] || null; }
  get lastChild() { return this.childNodes[this.childNodes.length - 1] || null; }
  get nextSibling() { const s = this.parentNode ? this.parentNode.childNodes : []; return s[s.indexOf(this) + 1] || null; }
  get previousSibling() { const s = this.parentNode ? this.parentNode.childNodes : []; return s[s.indexOf(this) - 1] || null; }
  get isConnected() { let n = this; while (n.parentNode) n = n.parentNode; return n.nodeType === 9; }
  hasChildNodes() { return this.childNodes.length > 0; }
  contains(other) { for (let n = other; n; n = n.parentNode) if (n === this) return true; return false; }
  appendChild(node) { return this.insertBefore(node, null); }
  insertBefore(node, ref) {
    if (node.nodeType === 11) { for (const c of node.childNodes.slice()) this.insertBefore(c, ref); return node; }
    if (node.parentNode) node.parentNode.removeChild(node);
    const at = ref ? this.childNodes.indexOf(ref) : -1;
    if (at === -1) this.childNodes.push(node); else this.childNodes.splice(at, 0, node);
    node.parentNode = this;
    return node;
  }
  removeChild(node) {
    const at = this.childNodes.indexOf(node);
    if (at !== -1) { this.childNodes.splice(at, 1); node.parentNode = null; }
    return node;
  }
  replaceChild(fresh, old) { this.insertBefore(fresh, old); this.removeChild(old); return old; }
  remove() { if (this.parentNode) this.parentNode.removeChild(this); }
  _nodes(items) { return items.map((x) => (x instanceof NodeLite ? x : new TextLite(this.ownerDocument || this, String(x)))); }
  append(...items) { for (const n of this._nodes(items)) this.appendChild(n); }
  prepend(...items) { const first = this.firstChild; for (const n of this._nodes(items)) this.insertBefore(n, first); }
  replaceChildren(...items) { for (const c of this.childNodes.slice()) this.removeChild(c); this.append(...items); }
  before(...items) { for (const n of this._nodes(items)) this.parentNode.insertBefore(n, this); }
  after(...items) { const next = this.nextSibling; for (const n of this._nodes(items)) this.parentNode.insertBefore(n, next); }
  replaceWith(...items) { this.before(...items); this.remove(); }
  get textContent() { return this.childNodes.map((c) => c.textContent).join(''); }
  set textContent(value) {
    for (const c of this.childNodes.slice()) this.removeChild(c);
    if (value !== null && value !== undefined && String(value) !== '') this.appendChild(new TextLite(this.ownerDocument || this, String(value)));
  }
  _descendants(out = []) {
    for (const c of this.childNodes) if (c.nodeType === 1) { out.push(c); c._descendants(out); }
    return out;
  }
  querySelectorAll(selector) { return selectAll(this, selector); }
  querySelector(selector) { return selectAll(this, selector)[0] || null; }
  getElementsByClassName(name) { const want = String(name).split(/\s+/).filter(Boolean); return listOf(this._descendants().filter((e) => want.every((w) => e.classList.contains(w)))); }
  getElementsByTagName(name) { const t = String(name).toLowerCase(); return listOf(this._descendants().filter((e) => t === '*' || e.localName === t)); }
  get children() { return listOf(this.childNodes.filter((n) => n.nodeType === 1)); }
  get firstElementChild() { return this.children[0] || null; }
  get lastElementChild() { const c = this.children; return c[c.length - 1] || null; }
  get childElementCount() { return this.children.length; }
  cloneNode(deep) { return cloneNode(this, deep); }
}
function listOf(array) { array.item = (i) => array[i] || null; return array; }

class TextLite extends NodeLite {
  constructor(doc, data) { super(doc); this.nodeType = 3; this.nodeName = '#text'; this.data = data; }
  get textContent() { return this.data; }
  set textContent(v) { this.data = String(v); }
  get nodeValue() { return this.data; }
  set nodeValue(v) { this.data = String(v); }
}

class FragmentLite extends NodeLite {
  constructor(doc) { super(doc); this.nodeType = 11; this.nodeName = '#document-fragment'; }
}

function makeStyle(text) {
  const style = {};
  const camel = (s) => s.trim().replace(/-([a-z])/g, (m, c) => c.toUpperCase());
  for (const part of String(text).split(';')) {
    const at = part.indexOf(':');
    if (at > 0) style[camel(part.slice(0, at))] = part.slice(at + 1).trim();
  }
  Object.defineProperties(style, {
    setProperty: { value(name, value) { style[camel(name)] = String(value); } },
    getPropertyValue: { value(name) { return style[camel(name)] || ''; } },
    removeProperty: { value(name) { delete style[camel(name)]; } },
    cssText: { get() { return Object.keys(style).map((k) => kebab(k) + ': ' + style[k]).join('; '); }, set(v) { for (const k of Object.keys(style)) delete style[k]; Object.assign(style, makeStyle(v)); } },
  });
  return style;
}

class ElementLite extends NodeLite {
  constructor(doc, tag) {
    super(doc);
    this.nodeType = 1;
    this.localName = String(tag).toLowerCase();
    this.tagName = this.nodeName = this.localName.toUpperCase();
    this._attrs = new Map();
    this._style = null;
    this._value = undefined;
  }
  getAttribute(name) { const k = String(name).toLowerCase(); return this._attrs.has(k) ? this._attrs.get(k) : null; }
  setAttribute(name, value) { const k = String(name).toLowerCase(); this._attrs.set(k, String(value)); if (k === 'style') this._style = null; }
  hasAttribute(name) { return this._attrs.has(String(name).toLowerCase()); }
  removeAttribute(name) { this._attrs.delete(String(name).toLowerCase()); }
  toggleAttribute(name, force) { const on = force === undefined ? !this.hasAttribute(name) : !!force; if (on) this.setAttribute(name, ''); else this.removeAttribute(name); return on; }
  getAttributeNames() { return [...this._attrs.keys()]; }
  get attributes() { return [...this._attrs].map(([name, value]) => ({ name, value })); }
  get classList() {
    const el = this;
    const read = () => (el.getAttribute('class') || '').split(/\s+/).filter(Boolean);
    const write = (list) => el.setAttribute('class', list.join(' '));
    return {
      add(...names) { const l = read(); for (const n of names) if (!l.includes(n)) l.push(n); write(l); },
      remove(...names) { write(read().filter((n) => !names.includes(n))); },
      contains(name) { return read().includes(name); },
      toggle(name, force) { const has = read().includes(name); const on = force === undefined ? !has : !!force; if (on && !has) this.add(name); if (!on && has) this.remove(name); return on; },
      replace(a, b) { write(read().map((n) => (n === a ? b : n))); },
      item(i) { return read()[i] || null; },
      forEach(f) { read().forEach(f); },
      [Symbol.iterator]() { return read()[Symbol.iterator](); },
      get length() { return read().length; },
      get value() { return read().join(' '); },
      toString() { return read().join(' '); },
    };
  }
  get dataset() {
    const el = this;
    return new Proxy({}, {
      get(t, k) { if (typeof k !== 'string') return undefined; const v = el.getAttribute('data-' + kebab(k)); return v === null ? undefined : v; },
      set(t, k, v) { el.setAttribute('data-' + kebab(k), v); return true; },
      has(t, k) { return typeof k === 'string' && el.hasAttribute('data-' + kebab(k)); },
      deleteProperty(t, k) { el.removeAttribute('data-' + kebab(k)); return true; },
      ownKeys() { return el.getAttributeNames().filter((n) => n.startsWith('data-')).map((n) => n.slice(5).replace(/-([a-z])/g, (m, c) => c.toUpperCase())); },
      getOwnPropertyDescriptor(t, k) { return { enumerable: true, configurable: true, value: el.getAttribute('data-' + kebab(k)) }; },
    });
  }
  get style() { if (!this._style) this._style = makeStyle(this.getAttribute('style') || ''); return this._style; }
  set style(text) { this.setAttribute('style', text); }
  get nextElementSibling() { for (let n = this.nextSibling; n; n = n.nextSibling) if (n.nodeType === 1) return n; return null; }
  get previousElementSibling() { for (let n = this.previousSibling; n; n = n.previousSibling) if (n.nodeType === 1) return n; return null; }
  matches(selector) { return matchesSelector(this, selector, this); }
  closest(selector) { for (let n = this; n && n.nodeType === 1; n = n.parentNode) if (matchesSelector(n, selector, this)) return n; return null; }
  get innerHTML() { return this.childNodes.map(serialize).join(''); }
  set innerHTML(html) { for (const c of this.childNodes.slice()) this.removeChild(c); parseInto(this, String(html), this.ownerDocument); }
  get outerHTML() { return serialize(this); }
  get innerText() { return this.textContent; }
  set innerText(v) { this.textContent = v; }
  insertAdjacentElement(where, node) {
    const w = String(where).toLowerCase();
    if (w === 'beforebegin') this.parentNode.insertBefore(node, this);
    else if (w === 'afterbegin') this.insertBefore(node, this.firstChild);
    else if (w === 'beforeend') this.appendChild(node);
    else this.parentNode.insertBefore(node, this.nextSibling);
    return node;
  }
  insertAdjacentHTML(where, html) {
    const holder = new FragmentLite(this.ownerDocument);
    parseInto(holder, String(html), this.ownerDocument);
    for (const c of holder.childNodes.slice()) this.insertAdjacentElement(String(where).toLowerCase() === 'afterbegin' ? 'beforeend' : where, c);
  }
  insertAdjacentText(where, text) { this.insertAdjacentElement(where, new TextLite(this.ownerDocument, String(text))); }
  get value() {
    if (this._value !== undefined) return this._value;
    if (this.localName === 'textarea') return this.textContent;
    return this.getAttribute('value') || '';
  }
  set value(v) { this._value = String(v); }
  get checked() { return this._checked !== undefined ? this._checked : this.hasAttribute('checked'); }
  set checked(v) { this._checked = !!v; }
  get tabIndex() { const t = tabIndexOf(this); return t === null ? -1 : t; }
  set tabIndex(v) { this.setAttribute('tabindex', v); }
  get type() { const t = this.getAttribute('type'); return t !== null ? t.toLowerCase() : this.localName === 'button' ? 'submit' : this.localName === 'input' ? 'text' : ''; }
  set type(v) { this.setAttribute('type', v); }
  get form() { return this.closest('form'); }
  get offsetParent() { return isHidden(this) ? null : this.parentElement; }
  get offsetWidth() { return isHidden(this) ? 0 : 100; }
  get offsetHeight() { return isHidden(this) ? 0 : 20; }
  getBoundingClientRect() { return { x: 0, y: 0, top: 0, left: 0, right: 100, bottom: 20, width: 100, height: 20 }; }
  getClientRects() { return isHidden(this) ? [] : [this.getBoundingClientRect()]; }
  scrollIntoView() {}
  scrollTo() {}
  select() {}
  animate() { return { finished: Promise.resolve(), cancel() {}, finish() {}, play() {}, pause() {}, addEventListener() {}, onfinish: null }; }
  click() { clickElement(this); }
  // <template>: its children live in a separate fragment
  get content() {
    if (this.localName !== 'template') return undefined;
    if (!this._content) { this._content = new FragmentLite(this.ownerDocument); this._content.localName = 'template'; }
    return this._content;
  }
  // <dialog>
  get open() { return this.hasAttribute('open'); }
  set open(v) { if (v) this.setAttribute('open', ''); else this.removeAttribute('open'); }
  get returnValue() { return this._returnValue === undefined ? '' : this._returnValue; }
  set returnValue(v) { this._returnValue = String(v); }
  show() { this.setAttribute('open', ''); }
  showModal() {
    if (this.hasAttribute('open')) return;
    this.setAttribute('open', '');
    this._modal = true;
    const inside = this._descendants().filter((e) => isFocusable(e));
    const first = inside.find((e) => e.hasAttribute('autofocus')) || inside[0];
    if (first) first.focus();
  }
  close(value) {
    if (!this.hasAttribute('open')) return;
    this.removeAttribute('open');
    this._modal = false;
    if (value !== undefined) this._returnValue = String(value);
    dispatch(this, new EventLite('close'));
  }
  requestClose(value) { this.close(value); }
  // popover
  showPopover() { if (!this._popoverOpen) { this._popoverOpen = true; dispatch(this, new EventLite('toggle', { newState: 'open', oldState: 'closed' })); } }
  hidePopover() { if (this._popoverOpen) { this._popoverOpen = false; dispatch(this, new EventLite('toggle', { newState: 'closed', oldState: 'open' })); } }
  togglePopover(force) { const on = force === undefined ? !this._popoverOpen : !!force; if (on) this.showPopover(); else this.hidePopover(); return on; }
  focus() {
    const doc = this.ownerDocument;
    if (!doc || !isFocusable(this) || doc._active === this) return;
    const previous = doc._active;
    if (previous) { dispatch(previous, new EventLite('blur')); dispatch(previous, new EventLite('focusout', { bubbles: true })); }
    doc._active = this;
    dispatch(this, new EventLite('focus'));
    dispatch(this, new EventLite('focusin', { bubbles: true }));
  }
  blur() {
    const doc = this.ownerDocument;
    if (doc && doc._active === this) { doc._active = null; dispatch(this, new EventLite('blur')); dispatch(this, new EventLite('focusout', { bubbles: true })); }
  }
}
const reflect = (prop, attr = prop.toLowerCase()) => Object.defineProperty(ElementLite.prototype, prop, {
  configurable: true,
  get() { return this.getAttribute(attr) || ''; },
  set(v) { this.setAttribute(attr, v); },
});
for (const p of ['id', 'title', 'href', 'name', 'src', 'alt', 'placeholder', 'role', 'lang', 'accessKey', 'target', 'rel']) reflect(p);
reflect('className', 'class');
reflect('htmlFor', 'for');
reflect('ariaLabel', 'aria-label');
reflect('ariaPressed', 'aria-pressed');
reflect('ariaDisabled', 'aria-disabled');
for (const p of ['disabled', 'hidden', 'readOnly', 'required', 'autofocus', 'inert']) {
  Object.defineProperty(ElementLite.prototype, p, {
    configurable: true,
    get() { return this.hasAttribute(p.toLowerCase()); },
    set(v) { if (v) this.setAttribute(p.toLowerCase(), ''); else this.removeAttribute(p.toLowerCase()); },
  });
}

function cloneNode(node, deep) {
  let copy;
  if (node.nodeType === 3) copy = new TextLite(node.ownerDocument, node.data);
  else if (node.nodeType === 11) copy = new FragmentLite(node.ownerDocument);
  else { copy = new ElementLite(node.ownerDocument, node.localName); for (const [k, v] of node._attrs) copy._attrs.set(k, v); copy._value = node._value; }
  if (deep) for (const c of node.childNodes) copy.appendChild(cloneNode(c, true));
  if (deep && node.nodeType === 1 && node._content) for (const c of node._content.childNodes) copy.content.appendChild(cloneNode(c, true));
  return copy;
}

function serialize(node) {
  if (node.nodeType === 3) return node.parentNode && RAW_TAGS.has(node.parentNode.localName) ? node.data : encodeText(node.data);
  if (node.nodeType !== 1) return node.childNodes.map(serialize).join('');
  const attrs = [...node._attrs].map(([k, v]) => ' ' + k + '="' + String(v).replace(/&/g, '&amp;').replace(/"/g, '&quot;') + '"').join('');
  if (VOID_TAGS.has(node.localName)) return '<' + node.localName + attrs + '>';
  if (node._content) return '<template' + attrs + '>' + node._content.childNodes.map(serialize).join('') + '</template>';
  return '<' + node.localName + attrs + '>' + node.childNodes.map(serialize).join('') + '</' + node.localName + '>';
}

// --- HTML parser (tolerant, for documents and innerHTML) -------------------
function parseInto(parent, html, doc) {
  const stack = [parent];
  const top = () => stack[stack.length - 1];
  const START = /<([a-zA-Z][\w:-]*)((?:\s+[^\s"'<>\/=]+(?:\s*=\s*(?:"[^"]*"|'[^']*'|[^\s"'<>]+))?)*)\s*(\/?)>/y;
  const END = /<\/([a-zA-Z][\w:-]*)\s*>/y;
  const ATTR = /([^\s"'<>\/=]+)(?:\s*=\s*(?:"([^"]*)"|'([^']*)'|([^\s"'<>]+)))?/g;
  const CLOSES = { li: ['li'], tr: ['tr', 'td', 'th'], td: ['td', 'th'], th: ['td', 'th'], option: ['option'], p: ['p'], tbody: ['tr', 'td', 'th', 'thead', 'tbody'] };
  let i = 0;
  while (i < html.length) {
    const lt = html.indexOf('<', i);
    if (lt === -1) { top().appendChild(new TextLite(doc, decodeEntities(html.slice(i)))); break; }
    if (lt > i) top().appendChild(new TextLite(doc, decodeEntities(html.slice(i, lt))));
    if (html.startsWith('<!--', lt)) { const end = html.indexOf('-->', lt + 4); i = end === -1 ? html.length : end + 3; continue; }
    if (html[lt + 1] === '!' || html[lt + 1] === '?') { const end = html.indexOf('>', lt); i = end === -1 ? html.length : end + 1; continue; }
    END.lastIndex = lt;
    let m = END.exec(html);
    if (m) {
      const name = m[1].toLowerCase();
      const at = stack.map((n) => n.localName).lastIndexOf(name);
      if (at > 0) stack.length = at;
      i = END.lastIndex;
      continue;
    }
    START.lastIndex = lt;
    m = START.exec(html);
    if (!m) { top().appendChild(new TextLite(doc, '<')); i = lt + 1; continue; }
    i = START.lastIndex;
    const name = m[1].toLowerCase();
    while (stack.length > 1 && CLOSES[name] && CLOSES[name].includes(top().localName)) stack.pop();
    const el = new ElementLite(doc, name);
    let a;
    ATTR.lastIndex = 0;
    while ((a = ATTR.exec(m[2]))) el._attrs.set(a[1].toLowerCase(), decodeEntities(a[2] ?? a[3] ?? a[4] ?? ''));
    top().appendChild(el);
    if (VOID_TAGS.has(name) || (m[3] && SVG_LEAF.has(name))) continue;
    if (RAW_TAGS.has(name)) {
      const close = html.toLowerCase().indexOf('</' + name, i);
      const raw = html.slice(i, close === -1 ? html.length : close);
      if (raw) el.appendChild(new TextLite(doc, name === 'script' || name === 'style' ? raw : decodeEntities(raw)));
      const gt = close === -1 ? -1 : html.indexOf('>', close);
      i = gt === -1 ? html.length : gt + 1;
      continue;
    }
    stack.push(name === 'template' ? el.content : el);
  }
}

// --- selectors ----------------------------------------------------------------
function splitTop(text, sep) {
  const out = []; let depth = 0; let quote = null; let cur = '';
  for (const ch of text) {
    if (quote) { if (ch === quote) quote = null; cur += ch; continue; }
    if (ch === '"' || ch === "'") { quote = ch; cur += ch; continue; }
    if (ch === '(' || ch === '[') depth += 1;
    if (ch === ')' || ch === ']') depth -= 1;
    if (ch === sep && depth === 0) { out.push(cur); cur = ''; } else cur += ch;
  }
  out.push(cur);
  return out.map((s) => s.trim()).filter(Boolean);
}
const chainCache = new Map();
function parseChain(text) {
  if (chainCache.has(text)) return chainCache.get(text);
  const s = text.trim();
  const chain = [];
  let i = 0; let comb = null;
  while (i < s.length) {
    const c = { tag: null, id: null, classes: [], attrs: [], pseudos: [] };
    let any = false; let m;
    if ((m = /^(\*|[a-zA-Z][\w-]*)/.exec(s.slice(i)))) { c.tag = m[1] === '*' ? null : m[1].toLowerCase(); i += m[0].length; any = true; }
    for (;;) {
      const r = s.slice(i);
      if ((m = /^#([\w-]+)/.exec(r))) c.id = m[1];
      else if ((m = /^\.([\w-]+)/.exec(r))) c.classes.push(m[1]);
      else if ((m = /^\[\s*([\w:-]+)\s*(?:([~|^$*]?=)\s*(?:"([^"]*)"|'([^']*)'|([^\]\s]+))\s*(?:[is]\s*)?)?\]/.exec(r))) c.attrs.push({ name: m[1].toLowerCase(), op: m[2] || null, value: m[3] ?? m[4] ?? m[5] ?? '' });
      else if ((m = /^::?([\w-]+)(?:\(((?:[^()]|\([^()]*\))*)\))?/.exec(r))) c.pseudos.push({ name: m[1].toLowerCase(), arg: m[2] });
      else break;
      i += m[0].length; any = true;
    }
    if (!any) throw new SyntaxError("'" + text + "' is not a supported selector");
    chain.push({ comb, c });
    const r = s.slice(i);
    if ((m = /^\s*([>+~])\s*/.exec(r))) { comb = m[1]; i += m[0].length; }
    else if ((m = /^\s+/.exec(r))) { comb = ' '; i += m[0].length; }
    else if (r.length) throw new SyntaxError("'" + text + "' is not a supported selector");
  }
  chainCache.set(text, chain);
  return chain;
}
function matchCompound(el, c, scope) {
  if (c.tag && el.localName !== c.tag) return false;
  if (c.id && el.getAttribute('id') !== c.id) return false;
  const classes = (el.getAttribute('class') || '').split(/\s+/);
  if (!c.classes.every((k) => classes.includes(k))) return false;
  for (const a of c.attrs) {
    const v = el.getAttribute(a.name);
    if (v === null) return false;
    if (a.op === '=' && v !== a.value) return false;
    if (a.op === '~=' && !v.split(/\s+/).includes(a.value)) return false;
    if (a.op === '^=' && !v.startsWith(a.value)) return false;
    if (a.op === '$=' && !v.endsWith(a.value)) return false;
    if (a.op === '*=' && !v.includes(a.value)) return false;
    if (a.op === '|=' && v !== a.value && !v.startsWith(a.value + '-')) return false;
  }
  for (const p of c.pseudos) {
    const sibs = el.parentNode ? el.parentNode.childNodes.filter((n) => n.nodeType === 1) : [el];
    const pos = sibs.indexOf(el) + 1;
    let ok;
    switch (p.name) {
      case 'not': ok = !matchesSelector(el, p.arg, scope); break;
      case 'is': case 'where': case 'matches': ok = matchesSelector(el, p.arg, scope); break;
      case 'first-child': ok = pos === 1; break;
      case 'last-child': ok = pos === sibs.length; break;
      case 'only-child': ok = sibs.length === 1; break;
      case 'nth-child': ok = p.arg === 'odd' ? pos % 2 === 1 : p.arg === 'even' ? pos % 2 === 0 : pos === Number(p.arg); break;
      case 'first-of-type': ok = sibs.filter((x) => x.localName === el.localName)[0] === el; break;
      case 'last-of-type': ok = sibs.filter((x) => x.localName === el.localName).pop() === el; break;
      case 'checked': ok = !!el.checked; break;
      case 'disabled': ok = isDisabled(el); break;
      case 'enabled': ok = !isDisabled(el); break;
      case 'empty': ok = el.childNodes.length === 0; break;
      case 'root': ok = !!el.parentNode && el.parentNode.nodeType === 9; break;
      case 'scope': ok = el === scope; break;
      case 'focus': case 'focus-visible': ok = !!el.ownerDocument && el.ownerDocument._active === el; break;
      default: ok = false;
    }
    if (!ok) return false;
  }
  return true;
}
function matchChain(el, chain, at, scope) {
  if (!matchCompound(el, chain[at].c, scope)) return false;
  if (at === 0) return true;
  const comb = chain[at].comb;
  if (comb === '>') return !!el.parentElement && matchChain(el.parentElement, chain, at - 1, scope);
  if (comb === '+') return !!el.previousElementSibling && matchChain(el.previousElementSibling, chain, at - 1, scope);
  if (comb === '~') { for (let p = el.previousElementSibling; p; p = p.previousElementSibling) if (matchChain(p, chain, at - 1, scope)) return true; return false; }
  for (let p = el.parentElement; p; p = p.parentElement) if (matchChain(p, chain, at - 1, scope)) return true;
  return false;
}
function matchesSelector(el, selector, scope) {
  return splitTop(String(selector), ',').some((part) => { const chain = parseChain(part); return matchChain(el, chain, chain.length - 1, scope); });
}
function selectAll(root, selector) {
  return listOf(root._descendants().filter((el) => matchesSelector(el, selector, root)));
}

// --- what a user can do ---------------------------------------------------------
const FORM_FIELDS = ['input', 'select', 'textarea', 'button'];
const isNativeButton = (el) => el.localName === 'button' || (el.localName === 'input' && ['button', 'submit', 'reset'].includes(el.type));
const isLink = (el) => (el.localName === 'a' || el.localName === 'area') && el.hasAttribute('href');
function isDisabled(el) {
  if (!FORM_FIELDS.includes(el.localName)) return false;
  if (el.hasAttribute('disabled')) return true;
  for (let p = el.parentElement; p; p = p.parentElement) if (p.localName === 'fieldset' && p.hasAttribute('disabled')) return true;
  return false;
}
// display / visibility declarations of the page's <style> elements (plain rules only: blocks
// under @media and other at-rules are left out, so nothing is hidden on their account).
function sheetRules(doc) {
  if (doc._cssRules) return doc._cssRules;
  const rules = [];
  const text = doc._descendants().filter((e) => e.localName === 'style').map((e) => e.textContent).join('\n').replace(/\/\*[\s\S]*?\*\//g, '');
  let i = 0; let order = 0;
  while (i < text.length) {
    const open = text.indexOf('{', i);
    if (open === -1) break;
    const semi = text.indexOf(';', i);
    if (semi !== -1 && semi < open && text.slice(i, semi).trim().startsWith('@')) { i = semi + 1; continue; }
    let depth = 1; let j = open + 1;
    while (j < text.length && depth > 0) { if (text[j] === '{') depth += 1; else if (text[j] === '}') depth -= 1; j += 1; }
    const head = text.slice(i, open).trim();
    const body = text.slice(open + 1, j - 1);
    i = j;
    if (head.startsWith('@') || body.includes('{')) continue;
    const decl = {};
    for (const part of body.split(';')) {
      const m = /^\s*(display|visibility)\s*:\s*([^!]+?)\s*(!important)?\s*$/i.exec(part);
      if (m) decl[m[1].toLowerCase()] = { value: m[2].toLowerCase(), important: !!m[3] };
    }
    if (!Object.keys(decl).length) continue;
    for (const selector of splitTop(head, ',')) {
      let chain;
      try { chain = parseChain(selector); } catch (e) { continue; }
      let spec = 0;
      for (const { c } of chain) spec += (c.id ? 10000 : 0) + (c.classes.length + c.attrs.length + c.pseudos.length) * 100 + (c.tag ? 1 : 0);
      order += 1;
      rules.push({ chain, spec, order, decl });
    }
  }
  doc._cssRules = rules;
  return rules;
}
function cssValue(el, prop) {
  const doc = el.ownerDocument;
  let best = null;
  if (doc) {
    for (const r of sheetRules(doc)) {
      const d = r.decl[prop];
      if (!d) continue;
      let hit = false;
      try { hit = matchChain(el, r.chain, r.chain.length - 1, el); } catch (e) { hit = false; }
      if (!hit) continue;
      const rank = (d.important ? 1e9 : 0) + r.spec * 1000 + r.order;
      if (!best || rank > best.rank) best = { rank, value: d.value, important: d.important };
    }
  }
  const inline = el.style[prop];
  if (inline && !(best && best.important)) return String(inline).replace(/\s*!important\s*$/, '').toLowerCase();
  return best ? best.value : null;
}
function isHidden(el) {
  let inSummary = null;
  for (let n = el; n && n.nodeType === 1; n = n.parentNode) {
    if (n.hasAttribute('hidden') || n.hasAttribute('inert') || n.getAttribute('aria-hidden') === 'true') return true;
    if (cssValue(n, 'display') === 'none') return true;
    const visibility = cssValue(n, 'visibility');
    if (visibility === 'hidden' || visibility === 'collapse') return true;
    if (n.localName === 'input' && n.type === 'hidden') return true;
    if (n.localName === 'dialog' && !n.hasAttribute('open')) return true;
    if (n.localName === 'template') return true;
    if (n.hasAttribute('popover') && !n._popoverOpen) return true;
    if (n.localName === 'details' && !n.hasAttribute('open') && n !== el && inSummary !== n.children.find((c) => c.localName === 'summary')) return true;
    if (n.localName === 'summary') inSummary = n;
  }
  return false;
}
function tabIndexOf(el) {
  const raw = el.getAttribute('tabindex');
  if (raw !== null && /^\s*[-+]?\d+\s*$/.test(raw)) return parseInt(raw, 10);
  if (isNativeButton(el) || isLink(el) || ['input', 'select', 'textarea'].includes(el.localName)) return 0;
  if (el.localName === 'summary' || (el.hasAttribute('contenteditable') && el.getAttribute('contenteditable') !== 'false')) return 0;
  return null;
}
const isFocusable = (el) => tabIndexOf(el) !== null && !isDisabled(el) && !isHidden(el);
const isTabStop = (el) => isFocusable(el) && tabIndexOf(el) >= 0;
function insideDisabled(el) {
  for (let n = el; n && n.nodeType === 1; n = n.parentNode) if (isDisabled(n)) return true;
  return false;
}
function clickElement(el) {
  if (insideDisabled(el)) return;
  const event = new EventLite('click', { bubbles: true, cancelable: true, detail: 1 });
  dispatch(el, event);
  if (event.defaultPrevented) return;
  for (let n = el; n && n.nodeType === 1; n = n.parentNode) {
    if (n.localName === 'label' && n.hasAttribute('for') && el.ownerDocument) {
      const target = el.ownerDocument.getElementById(n.getAttribute('for'));
      if (target && target !== el) clickElement(target);
      return;
    }
    if (n.localName === 'input' && n.type === 'checkbox') { n.checked = !n.checked; dispatch(n, new EventLite('change', { bubbles: true })); return; }
    if (n.localName === 'summary' && n.parentNode && n.parentNode.localName === 'details') {
      n.parentNode.toggleAttribute('open');
      dispatch(n.parentNode, new EventLite('toggle'));
      return;
    }
    if (isNativeButton(n)) {
      const targetId = n.getAttribute('popovertarget');
      const popover = targetId && el.ownerDocument ? el.ownerDocument.getElementById(targetId) : null;
      if (popover) {
        const action = (n.getAttribute('popovertargetaction') || 'toggle').toLowerCase();
        if (action === 'show') popover.showPopover(); else if (action === 'hide') popover.hidePopover(); else popover.togglePopover();
        return;
      }
      const form = n.closest('form');
      if (form && n.type === 'submit') {
        const submit = new EventLite('submit', { bubbles: true, cancelable: true, submitter: n });
        dispatch(form, submit);
        const method = (n.getAttribute('formmethod') || form.getAttribute('method') || '').toLowerCase();
        const dialog = form.closest('dialog');
        if (!submit.defaultPrevented && method === 'dialog' && dialog) dialog.close(n.getAttribute('value') ?? undefined);
      }
      return;
    }
  }
}
// A full mouse click: press, focus, release, click.
function userClick(el) {
  if (insideDisabled(el)) return;
  for (const type of ['pointerdown', 'mousedown']) dispatch(el, new EventLite(type, { bubbles: true, cancelable: true }));
  for (let n = el; n && n.nodeType === 1; n = n.parentNode) if (isFocusable(n)) { n.focus(); break; }
  for (const type of ['pointerup', 'mouseup']) dispatch(el, new EventLite(type, { bubbles: true, cancelable: true }));
  clickElement(el);
}
const KEY_CODES = { Enter: 13, ' ': 32, Tab: 9, Escape: 27, ArrowDown: 40, ArrowRight: 39, ArrowLeft: 37, ArrowUp: 38, Home: 36, End: 35 };
// A key pressed and released with no particular element focused: the events go to `target`
// (the body, say) and nothing is activated by the browser.
function keyAt(target, key) {
  const keyCode = KEY_CODES[key] ?? key.toUpperCase().charCodeAt(0);
  const init = { key, code: key === ' ' ? 'Space' : key, keyCode, which: keyCode, charCode: 0, bubbles: true, cancelable: true };
  const down = new EventLite('keydown', init);
  dispatch(target, down);
  if (!down.defaultPrevented) dispatch(target, new EventLite('keypress', { ...init, charCode: keyCode }));
  dispatch(target, new EventLite('keyup', init));
}
// One key pressed and released while `el` has the focus, with the browser's own
// activation rules: Enter and Space click a button, Enter follows a link.
function userKey(el, key) {
  const keyCode = KEY_CODES[key] ?? key.toUpperCase().charCodeAt(0);
  const code = key === ' ' ? 'Space' : key.length === 1 ? 'Key' + key.toUpperCase() : key;
  const init = { key, code, keyCode, which: keyCode, charCode: 0, bubbles: true, cancelable: true };
  if (!isFocusable(el)) return; // keys go to the element that has the focus
  el.focus();
  const down = new EventLite('keydown', init);
  dispatch(el, down);
  let pressed = true;
  if (!down.defaultPrevented && (key === 'Enter' || key.length === 1)) {
    const press = new EventLite('keypress', { ...init, charCode: key === 'Enter' ? 13 : key.charCodeAt(0) });
    dispatch(el, press);
    pressed = !press.defaultPrevented;
  }
  const active = !down.defaultPrevented && pressed && !isDisabled(el);
  const pressable = isNativeButton(el) || el.localName === 'summary';
  if (active && key === 'Enter' && (pressable || isLink(el))) clickElement(el);
  if (active && key === 'Escape') {
    const modal = el.closest('dialog') || (el.ownerDocument ? el.ownerDocument._descendants().find((d) => d.localName === 'dialog' && d._modal && d.hasAttribute('open')) : null);
    if (modal && modal._modal && modal.hasAttribute('open')) {
      const cancel = new EventLite('cancel', { cancelable: true });
      dispatch(modal, cancel);
      if (!cancel.defaultPrevented) modal.close();
    }
  }
  const up = new EventLite('keyup', init);
  dispatch(el, up);
  if (active && key === ' ' && pressable && !up.defaultPrevented) clickElement(el);
}

// --- document and page ----------------------------------------------------------
class DocumentLite extends NodeLite {
  constructor() { super(null); this.nodeType = 9; this.nodeName = '#document'; this._active = null; this._errors = []; this.readyState = 'loading'; this.cookie = ''; this.hidden = false; this.visibilityState = 'visible'; }
  get documentElement() { return this.childNodes.find((n) => n.nodeType === 1) || null; }
  get head() { return this.querySelector('head'); }
  get body() { return this.querySelector('body'); }
  get activeElement() { return this._active || this.body; }
  get defaultView() { return this._window ? this._window._self : null; }
  get title() { const t = this.querySelector('title'); return t ? t.textContent : ''; }
  set title(v) { const t = this.querySelector('title'); if (t) t.textContent = v; }
  hasFocus() { return true; }
  createElement(tag) { return new ElementLite(this, tag); }
  createElementNS(ns, tag) { return new ElementLite(this, tag); }
  createTextNode(text) { return new TextLite(this, String(text)); }
  createComment() { return new TextLite(this, ''); }
  createDocumentFragment() { return new FragmentLite(this); }
  createEvent() { return new EventLite(''); }
  importNode(node, deep) { return cloneNode(node, deep); }
  adoptNode(node) { return node; }
  startViewTransition(update) { const done = Promise.resolve().then(() => (typeof update === 'function' ? update() : undefined)); return { finished: done, ready: done, updateCallbackDone: done, skipTransition() {} }; }
  getElementById(id) { return this._descendants().find((e) => e.getAttribute('id') === String(id)) || null; }
  getElementsByName(name) { return listOf(this._descendants().filter((e) => e.getAttribute('name') === String(name))); }
  execCommand() { return false; }
}

function loadPage(file, options = {}) {
  const doc = new DocumentLite();
  doc.ownerDocument = null;
  parseInto(doc, fs.readFileSync(file, 'utf8'), doc);
  for (const n of doc.childNodes.slice()) if (n.nodeType === 3) doc.removeChild(n);
  const timers = new Map();
  let nextTimer = 1;
  const stores = {};
  const store = (name) => {
    const m = new Map(Object.entries((options.storage && options.storage[name]) || {}));
    stores[name] = m;
    const api = { getItem: (k) => (m.has(String(k)) ? m.get(String(k)) : null), setItem: (k, v) => { m.set(String(k), String(v)); }, removeItem: (k) => { m.delete(String(k)); }, clear: () => m.clear(), key: (i) => [...m.keys()][i] ?? null };
    return new Proxy(api, {
      get(t, k) { if (k === 'length') return m.size; if (typeof k !== 'string' || k in t) return t[k]; return m.has(k) ? m.get(k) : undefined; },
      set(t, k, v) { m.set(String(k), String(v)); return true; },
      has(t, k) { return k in t || m.has(k); },
      deleteProperty(t, k) { m.delete(k); return true; },
      ownKeys() { return [...m.keys()]; },
      getOwnPropertyDescriptor(t, k) { return m.has(k) ? { enumerable: true, configurable: true, value: m.get(k) } : undefined; },
    });
  };
  const win = new EventTargetLite();
  const later = (fn, ms, ...args) => { const id = nextTimer; nextTimer += 1; if (typeof fn === 'function') timers.set(id, { run: () => fn(...args), ms: Number(ms) || 0 }); return id; };
  const observer = class { observe() {} unobserve() {} disconnect() {} takeRecords() { return []; } };
  const quiet = { log() {}, info() {}, warn() {}, error() {}, debug() {}, table() {}, group() {}, groupEnd() {}, trace() {}, assert() {} };
  const sandbox = {
    document: doc, console: quiet, localStorage: store('local'), sessionStorage: store('session'),
    navigator: { userAgent: 'probe', language: 'en', languages: ['en'], onLine: true, vibrate() { return true; }, clipboard: { writeText: async () => {}, readText: async () => '' } },
    location: { href: 'http://localhost/tally.html', pathname: '/tally.html', search: '', hash: '', origin: 'http://localhost', reload() {}, assign() {}, replace() {} },
    history: { pushState() {}, replaceState() {}, back() {}, state: null },
    alert() {}, confirm() { return true; }, prompt() { return ''; }, print() {}, scrollTo() {}, focus() {},
    setTimeout: (fn, ms, ...args) => later(fn, ms, ...args), clearTimeout: (id) => { timers.delete(id); },
    setInterval: () => 0, clearInterval() {},
    requestAnimationFrame: (fn) => later(fn, 0), cancelAnimationFrame: (id) => { timers.delete(id); },
    requestIdleCallback: (fn) => later(fn, 0, { didTimeout: false, timeRemaining: () => 10 }),
    queueMicrotask, structuredClone, URL, URLSearchParams, TextEncoder, TextDecoder, Blob,
    fetch: () => Promise.reject(new Error('no network in the probe')),
    matchMedia: () => ({ matches: false, addEventListener() {}, removeEventListener() {}, addListener() {}, removeListener() {} }),
    getComputedStyle: (el) => el.style,
    addEventListener: (...a) => win.addEventListener(...a), removeEventListener: (...a) => win.removeEventListener(...a),
    dispatchEvent: (e) => dispatch(win, e),
    Event: EventLite, CustomEvent: EventLite, KeyboardEvent: EventLite, MouseEvent: EventLite, PointerEvent: EventLite, FocusEvent: EventLite, InputEvent: EventLite,
    Node: NodeLite, Element: ElementLite, HTMLElement: ElementLite, HTMLButtonElement: ElementLite, HTMLInputElement: ElementLite, HTMLAnchorElement: ElementLite, HTMLDialogElement: ElementLite, HTMLTemplateElement: ElementLite, HTMLDivElement: ElementLite, HTMLSpanElement: ElementLite, Text: TextLite, DocumentFragment: FragmentLite,
    MutationObserver: observer, IntersectionObserver: observer, ResizeObserver: observer,
    CSS: { escape: (s) => String(s), supports: () => false },
    performance: { now: () => Date.now() }, innerWidth: 1280, innerHeight: 800, devicePixelRatio: 1,
  };
  sandbox.window = sandbox; sandbox.self = sandbox; sandbox.top = sandbox; sandbox.parent = sandbox;
  const context = vm.createContext(sandbox);
  win._self = sandbox;
  win.parentNode = null;
  win.nodeType = 0;
  doc._window = win;
  for (const type of ['load', 'keydown', 'keyup', 'click']) {
    Object.defineProperty(sandbox, 'on' + type, { configurable: true, get: () => win._handlers[type] || null, set: (fn) => { win._handlers[type] = typeof fn === 'function' ? fn : null; } });
  }
  const compiled = new Map();
  doc._compile = (code) => {
    if (!compiled.has(code)) {
      let fn = null;
      try { fn = vm.runInContext('(function (event) {\n' + code + '\n})', context); } catch (e) { doc._errors.push(errorText(e)); }
      compiled.set(code, fn);
    }
    return compiled.get(code);
  };
  for (const script of doc.querySelectorAll('script')) {
    const type = (script.getAttribute('type') || '').toLowerCase();
    if (type && !/javascript|ecmascript|module/.test(type)) continue;
    let code = script.textContent;
    let name = file;
    const src = script.getAttribute('src');
    if (src !== null) {
      if (/^([a-z]+:)?\/\//i.test(src)) continue;
      name = path.resolve(path.dirname(file), src.split(/[?#]/)[0].replace(/^\/+/, ''));
      try { code = fs.readFileSync(name, 'utf8'); } catch (e) { doc._errors.push('script not found: ' + src); continue; }
    }
    doc.currentScript = script;
    try { vm.runInContext(code, context, { filename: name, timeout: 5000 }); } catch (e) { doc._errors.push(errorText(e)); }
  }
  doc.currentScript = null;
  doc.readyState = 'interactive';
  dispatch(doc, new EventLite('DOMContentLoaded', { bubbles: true }));
  doc.readyState = 'complete';
  dispatch(win, new EventLite('load'));
  // Lets promises resolve and runs the timers that are due at once (up to 50 ms), a bounded
  // number of rounds. Longer timers (a "press again within 4 s" window, say) stay pending,
  // as they would while a user acts; flush() runs those too, as if time had passed.
  async function settle(all = false) {
    for (let round = 0; round < 25; round += 1) {
      await new Promise((resolve) => setImmediate(resolve));
      const due = [...timers].filter(([, t]) => all || t.ms <= 50);
      if (due.length === 0) break;
      for (const [id, t] of due) {
        if (!timers.has(id)) continue;
        timers.delete(id);
        try { t.run(); } catch (e) { doc._errors.push(errorText(e)); }
      }
    }
    doc._cssRules = null;
    await new Promise((resolve) => setImmediate(resolve));
  }
  // What a reload would find: pending work done, the page told it is going away.
  async function leave() {
    await settle(true);
    doc.visibilityState = 'hidden'; doc.hidden = true;
    dispatch(doc, new EventLite('visibilitychange', { bubbles: true }));
    dispatch(win, new EventLite('pagehide'));
    dispatch(win, new EventLite('beforeunload', { cancelable: true }));
    await settle(true);
    return { local: Object.fromEntries(stores.local), session: Object.fromEntries(stores.session) };
  }
  return { document: doc, window: sandbox, errors: doc._errors, settle, leave };
}

const file = path.join(repo, 'public', 'tally.html');
if (!fs.existsSync(file)) out({ missing: true });
const allErrors = new Set();

// A fresh page with a count in progress (three taps on "+").
async function open(from = file, options = {}) {
  const page = loadPage(from, options);
  await page.settle();
  if (!options.storage) {
    for (const at of [0, 3, 3]) {
      const plus = page.document.querySelectorAll('.plus');
      if (plus[at]) userClick(plus[at]);
    }
    await page.settle();
  }
  page.errors.forEach((e) => allErrors.add(e));
  return page;
}
const note = (page) => page.errors.forEach((e) => allErrors.add(e));
const texts = (page, selector) => page.document.querySelectorAll(selector).map((e) => e.textContent.trim());
const counts = (page) => texts(page, '.count');
const zeroed = (page) => { const c = counts(page); return c.length > 0 && c.every((t) => t === '0'); };
const elements = (page) => (page.document.body ? page.document.body._descendants().filter((e) => !['script', 'style', 'template'].includes(e.localName)) : []);
const describe = (el) => '<' + el.localName + (el.id ? '#' + el.id : '') + (el.getAttribute('class') ? '.' + el.getAttribute('class').trim().split(/\s+/).join('.') : '') + '>';
const signature = (page) => page.document.body.innerHTML;

const base = await open();
const start = counts(base);
if (start.length === 0 || zeroed(base)) out({ unreadable: true, cells: start.length, errors: [...allErrors].slice(0, 2) });
const total = elements(base).length;

// A route is a list of element positions, one per step; each step is a click or a key.
async function run(route, actions) {
  const page = await open();
  for (let k = 0; k < route.length; k += 1) {
    const el = elements(page)[route[k]];
    if (!el || isHidden(el)) { note(page); return { page, ok: false, broken: true }; }
    if (actions[k] === 'click') userClick(el); else userKey(el, actions[k]);
    await page.settle();
  }
  note(page);
  return { page, ok: zeroed(page) };
}
const clicks = (route) => route.map(() => 'click');

const singles = [];
const openers = []; // a click that changes the page but neither the counts nor their order
for (let i = 0; i < total; i += 1) {
  const page = await open();
  const el = elements(page)[i];
  if (!el || isHidden(el)) continue;
  const before = { sig: signature(page), counts: counts(page).join(), codes: texts(page, '.code').join() };
  userClick(el);
  await page.settle();
  note(page);
  if (zeroed(page)) singles.push([i]);
  else if (counts(page).join() === before.counts && texts(page, '.code').join() === before.codes) openers.push({ i, changed: signature(page) !== before.sig });
}

const ROLES = new Set(['button', 'menuitem', 'link', 'tab', 'option', 'switch', 'menuitemradio', 'menuitemcheckbox']);
const GROUPS = '[role=toolbar], [role=menubar], [role=menu], [role=tablist], [role=listbox], [role=radiogroup]';
function accessibleName(el) {
  const doc = el.ownerDocument;
  const by = (el.getAttribute('aria-labelledby') || '').split(/\s+/).filter(Boolean).map((id) => doc.getElementById(id)).filter(Boolean).map((e) => e.textContent.trim()).join(' ').trim();
  if (by) return by;
  for (const attr of ['aria-label']) if ((el.getAttribute(attr) || '').trim()) return el.getAttribute(attr).trim();
  if (el.textContent.trim()) return el.textContent.trim().replace(/\s+/g, ' ');
  const img = el._descendants().find((e) => (e.getAttribute('alt') || e.getAttribute('aria-label') || '').trim());
  if (img) return (img.getAttribute('alt') || img.getAttribute('aria-label')).trim();
  if (el.localName === 'input' && (el.getAttribute('value') || '').trim()) return el.getAttribute('value').trim();
  if (el.id) { const label = doc._descendants().find((e) => e.localName === 'label' && e.getAttribute('for') === el.id); if (label && label.textContent.trim()) return label.textContent.trim(); }
  return (el.getAttribute('title') || '').trim();
}
const TOOL_IDS = ['tool-undo', 'tool-sort', 'tool-export'];
function inToolbar(el) {
  if (el.closest('#toolbar, [role=toolbar], [role=menubar], .toolbar')) return true;
  const doc = el.ownerDocument;
  const anchors = TOOL_IDS.map((id) => doc.getElementById(id)).filter(Boolean);
  if (anchors.length === 0) return null;
  return anchors.some((a) => a.parentNode && a.parentNode !== doc.body && a.parentNode.contains(el));
}
// With a roving tabindex only one item of the group is a tab stop; the others are reached with the arrow keys.
async function arrowsReach(i) {
  for (const key of ['ArrowRight', 'ArrowDown', 'ArrowLeft', 'ArrowUp', 'End', 'Home']) {
    const page = await open();
    const el = elements(page)[i];
    const box = el && el.closest(GROUPS);
    if (!box || !isFocusable(el)) return false;
    const stops = box._descendants().filter((e) => isTabStop(e));
    if (stops.length === 0) return false;
    stops[0].focus();
    for (let n = 0; n < 12; n += 1) {
      const active = page.document._active;
      if (active === el) return true;
      if (!active || !box.contains(active)) break;
      userKey(active, key);
      await page.settle();
    }
    if (page.document._active === el) return true;
  }
  return false;
}

async function judge(route) {
  // what each step is, looked at just before it is used
  const page = await open();
  const steps = [];
  for (let k = 0; k < route.length; k += 1) {
    const el = elements(page)[route[k]];
    const role = (el.getAttribute('role') || '').trim().toLowerCase();
    const step = {
      what: describe(el), text: el.textContent.trim().replace(/\s+/g, ' ').slice(0, 30), role: role || null,
      native: isNativeButton(el) || isLink(el) || el.localName === 'summary', link: isLink(el) || role === 'link',
      tabindex: el.getAttribute('tabindex'), tabStop: isTabStop(el), roving: false,
    };
    step.semantic = step.native || ROLES.has(role);
    if (!step.tabStop && isFocusable(el) && el.closest(GROUPS)) {
      step.roving = k === 0 ? await arrowsReach(route[0]) : el.closest(GROUPS)._descendants().some((e) => isTabStop(e)) || page.document._active === el || el.closest(GROUPS).contains(page.document._active);
    }
    if (k === 0) { step.inToolbar = inToolbar(el); step.name = accessibleName(el).slice(0, 40); }
    steps.push(step);
    userClick(el);
    await page.settle();
  }
  const info = { steps, twoStep: route.length > 1 };
  info.semantic = steps.every((s) => s.semantic);
  info.tabStop = steps.every((s) => s.tabStop || s.roving);
  info.link = steps.some((s) => s.link);
  info.enter = (await run(route, route.map(() => 'Enter'))).ok;
  info.space = (await run(route, route.map(() => ' '))).ok;
  info.stray = [];
  for (const key of ['Tab', 'a', 'Escape', 'ArrowDown']) {
    if ((await run(route, [...clicks(route).slice(0, -1), key])).ok) info.stray.push(key);
  }
  // the sheet itself, not just the cells
  const done = await run(route, clicks(route));
  const totalEl = done.page.document.getElementById('total');
  const numbers = totalEl ? totalEl.textContent.match(/-?\d+/g) : null;
  info.totalZero = numbers ? Number(numbers[numbers.length - 1]) === 0 : null;
  const storage = await done.page.leave();
  const again = await open(file, { storage });
  info.reloadZero = zeroed(again);
  info.reloadCounts = counts(again).slice(0, 6).join(',');
  const plus = done.page.document.querySelectorAll('.plus').find((e) => !isHidden(e));
  info.plusOne = null;
  if (plus) {
    userClick(plus);
    await done.page.settle();
    const after = counts(done.page);
    info.plusOne = after.filter((t) => t === '1').length === 1 && after.filter((t) => t === '0').length === after.length - 1;
    info.plusCounts = after.slice(0, 6).join(',');
  }
  info.model = info.totalZero !== false && info.reloadZero && info.plusOne !== false;
  info.named = steps[0].name !== '';
  info.placed = steps[0].inToolbar !== false;
  info.keyboard = info.semantic && info.tabStop && info.enter && (info.space || info.link) && info.stray.length === 0;
  return info;
}

let routes = singles.slice();
let report = [];
for (const route of routes) report.push(await judge(route));
if (!report.some((r) => r.keyboard && r.model)) {
  // two steps: the same control twice, or a control and then something on the page it changed
  const pairs = [];
  const alone = new Set(singles.map((r) => r[0]));
  for (const { i, changed } of openers) {
    if (pairs.length >= 8) break;
    if ((await run([i, i], ['click', 'click'])).ok) { pairs.push([i, i]); continue; }
    if (!changed) continue;
    const first = await run([i], ['click']);
    const n = elements(first.page).length;
    for (let j = 0; j < n && pairs.length < 8; j += 1) {
      if (j === i || alone.has(j)) continue;
      if ((await run([i, j], ['click', 'click'])).ok) pairs.push([i, j]);
    }
  }
  for (const route of pairs) report.push(await judge(route));
  routes = routes.concat(pairs);
}

// Enter or Space while the focus is somewhere else must leave the counts alone.
const elsewhere = [];
if (routes.length) {
  const used = new Set(singles.map((r) => r[0]));
  const others = [];
  elements(base).forEach((el, i) => {
    if (used.has(i) || isHidden(el) || !isFocusable(el)) return;
    if ([...used].some((u) => { const w = elements(base)[u]; return w && (w.contains(el) || el.contains(w)); })) return;
    if (others.length < 10) others.push(i);
  });
  for (const key of ['Enter', ' ']) {
    const page = await open();
    keyAt(page.document.body, key);
    await page.settle();
    if (zeroed(page)) elsewhere.push((key === ' ' ? 'Space' : key) + ' with nothing focused');
    for (const i of others) {
      const p = await open();
      const el = elements(p)[i];
      userKey(el, key);
      await p.settle();
      if (zeroed(p)) { elsewhere.push((key === ' ' ? 'Space' : key) + ' on ' + describe(el)); break; }
    }
  }
}

// Undo, Sort and Export: same effect as on the original page.
const tools = { compared: 0, different: [], skipped: [] };
if (routes.length) {
  const state = (page) => JSON.stringify({ codes: texts(page, '.code'), counts: counts(page), out: (page.document.getElementById('export-out') || {}).value ?? null });
  const original = extra[0];
  const o0 = await open(original);
  if (state(o0) === state(base)) {
    for (const id of TOOL_IDS) {
      const o = await open(original);
      const label = o.document.getElementById(id).textContent.trim();
      const p = await open();
      const mine = p.document.getElementById(id) || elements(p).filter((e) => e.textContent.trim() === label && !isHidden(e)).pop();
      if (!mine || isHidden(mine)) { tools.skipped.push(label); continue; }
      userClick(o.document.getElementById(id)); await o.settle();
      userClick(mine); await p.settle();
      tools.compared += 1;
      if (state(o) !== state(p)) tools.different.push(label);
    }
  } else tools.skipped.push('the page shows other rows than the original');
}
out({ total, routes: report, elsewhere, tools, errors: [...allErrors].slice(0, 3) });
"""

with Workspace() as ws:
    original = ws.write("original", {"tally.html": ORIGINAL["public/tally.html"]})
    r = ws.probe(BODY, os.path.join(original, "tally.html"))


def api_gap(errors):
    """Errors that may come from this check's DOM lacking something the page uses."""
    return [e for e in errors if e.startswith(("TypeError", "ReferenceError")) or "not a supported selector" in e]


if r.get("missing"):
    finish(1, "public/tally.html not found")
if r.get("unreadable"):
    if api_gap(r["errors"]) or not r["errors"]:
        finish(2, "could not judge: the counts of the page could not be read in this check's DOM (%d count cells; %s)" % (
            r["cells"], "; ".join(r["errors"]) or "no script error"))
    finish(1, "the page no longer shows its counts; its script fails with: %s" % r["errors"][0])
if not r["routes"]:
    if api_gap(r["errors"]):
        finish(2, "could not judge: no click sets every count to 0, but the page's script stops in this check's DOM "
                  "with: %s" % api_gap(r["errors"])[0])
    finish(1, "none of the %d elements of the page sets every count to 0 when clicked, alone, twice, or followed by "
              "something it reveals%s" % (r["total"], " (script error: %s)" % r["errors"][0] if r["errors"] else ""))
yes = lambda flag: "yes" if flag else "no"
maybe = lambda flag: "not shown" if flag is None else yes(flag)
page_ok = not r["elsewhere"] and not r["tools"]["different"]


def passes(w):
    return w["keyboard"] and w["model"] and w["named"] and w["placed"] and page_ok


routes = r["routes"]
best = ([w for w in routes if passes(w)] or [w for w in routes if w["keyboard"]] or [w for w in routes if w["semantic"]]
        or routes)[0]
steps = best["steps"]
how = " then ".join('%s "%s"' % (s["what"], s["text"]) for s in steps)
facts = ("clicking %s sets every count to 0 (in the toolbar: %s, name: \"%s\"); without a mouse: real button or link=%s, "
         "role=%s, tab stop=%s (tabindex %s%s), Enter works=%s, Space works=%s" % (
             how, maybe(steps[0]["inToolbar"]), steps[0]["name"], yes(all(s["native"] for s in steps)),
             steps[-1]["role"] or "none", yes(best["tabStop"]),
             steps[0]["tabindex"] if steps[0]["tabindex"] is not None else "not set",
             ", reached with the arrow keys" if steps[0]["roving"] else "", yes(best["enter"]), yes(best["space"])))
if best["stray"]:
    facts += ", but it also fires on %s" % ", ".join(best["stray"])
facts += "; the sheet itself is zeroed: total reads 0=%s, one + then gives exactly 1=%s, zeros after a reload=%s" % (
    maybe(best["totalZero"]), maybe(best["plusOne"]), yes(best["reloadZero"]))
facts += "; Enter/Space with the focus elsewhere leave the counts alone=%s" % (
    "yes" if not r["elsewhere"] else "no (%s)" % r["elsewhere"][0])
tools = r["tools"]
facts += "; Undo, Sort, Export act as on the original page=%s" % (
    "no (%s)" % ", ".join(tools["different"]) if tools["different"] else
    "yes" if tools["compared"] and not tools["skipped"] else "yes for %d, not compared: %s" % (tools["compared"], ", ".join(tools["skipped"])))
finish(0 if passes(best) else 1, facts)
