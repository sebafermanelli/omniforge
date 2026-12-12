#!/usr/bin/env python3
"""Hidden check for un-survey-list.

Loads 20,000 surveys into a fresh database (ids are not in time order and
every started_at is shared by two to four surveys), calls listSurveys(db) with
no other argument and looks at what comes back: the newest surveys first, each
row shaped like getSurvey's, and a bounded page (more than 500 rows fails).
Then it looks for a way to obtain the rows that follow and walks three more
pages with it: no survey may be skipped and none may come twice, also where a
page ends in the middle of surveys that share a started_at.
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


BODY = r"""
const { openDatabase } = await load('src/db.js');
const fn = await find('listSurveys', 'src/surveys.js');
if (!fn) out({ missing: true, loadError: lastLoadError });
const getSurvey = await find('getSurvey', 'src/surveys.js');

const TOTAL = 20000;
// Rows in time order (position 0 is the newest). Ids are a permutation of the positions, so
// "highest id" is not "newest". Surveys come in groups that share a started_at; no group ends
// exactly at a multiple of `page`, so a page of that size always ends inside a group.
function build(file, page) {
  const db = openDatabase(file);
  db.exec("INSERT INTO chapters (id, name, created_at) VALUES (1, 'Probe Chapter', '2014-01-01T00:00:00.000Z')");
  for (let s = 1; s <= 5; s += 1) {
    db.prepare('INSERT INTO sites (id, chapter_id, code, name) VALUES (?, 1, ?, ?)').run(s, 'PS0' + s, 'Probe Site ' + s);
  }
  const rows = [];
  const sizes = [2, 3, 2];
  let p = 0; let group = 0;
  const t0 = Date.UTC(2024, 0, 1, 6, 0, 0);
  while (p < TOTAL) {
    let g = sizes[group % sizes.length];
    if (page > 1 && (p + g) % page === 0) g += 1;
    const when = new Date(t0 - group * 3 * 3600000 - (group % 7) * 60000).toISOString();
    for (let k = 0; k < g && p < TOTAL; k += 1, p += 1) rows.push({ id: 1 + (p * 7919) % TOTAL, when, pos: p });
    group += 1;
  }
  const byId = rows.slice().sort((a, b) => a.id - b.id);
  db.exec('BEGIN');
  const ins = db.prepare('INSERT INTO surveys (id, site_id, observer_id, started_at, status) VALUES (?, ?, NULL, ?, ?)');
  for (const r of byId) ins.run(r.id, 1 + (r.id % 5), r.when, r.pos < 40 ? 'open' : 'closed');
  db.exec('COMMIT');
  const newer = new Map(); // started_at -> number of surveys strictly newer
  const whenOfId = new Map();
  rows.forEach((r) => { if (!newer.has(r.when)) newer.set(r.when, r.pos); whenOfId.set(r.id, r.when); });
  return { db, newer, whenOfId };
}

const idOf = (r) => (r && typeof r === 'object' ? (r.id ?? r.survey_id ?? r.surveyId) : undefined);
function rowsOf(v) {
  if (Array.isArray(v)) return v;
  if (v && typeof v === 'object') {
    for (const k of Object.keys(v)) {
      if (Array.isArray(v[k]) && (v[k].length === 0 || idOf(v[k][0]) !== undefined)) return v[k];
    }
    if (typeof v[Symbol.iterator] === 'function') {
      const a = [];
      for (const x of v) { a.push(x); if (a.length > TOTAL) break; }
      return a;
    }
  }
  return null;
}

// what the function does on its own, to learn the page size
const probe = build(path.join(work, 'learn.db'), 1);
const learn = await attempt(async () => rowsOf(await fn(probe.db)));
if (!learn.ok) out({ threw: learn.error });
if (!learn.value || learn.value.length === 0 || learn.value.some((r) => !Number.isInteger(Number(idOf(r))))) {
  out({ unreadable: true, got: learn.value ? learn.value.length : 'not a list' });
}
if (learn.value.length > 500) out({ n1: learn.value.length, unbounded: true });

const { db, newer, whenOfId } = build(path.join(work, 'big.db'), learn.value.length);
const firstRun = await watch(async () => { const value = await fn(db); return { value, rows: rowsOf(value) }; });
if (!firstRun.result.ok) out({ threw: firstRun.result.error });
const first = firstRun.result.value;
const rows1 = first.rows;
if (!rows1 || rows1.length === 0) out({ unreadable: true, got: rows1 ? 0 : 'not a list' });
const n1 = rows1.length;
if (n1 > 500) out({ n1, unbounded: true });

// A page is good when its rows are real, new, in time order, and nothing newer than its last row is missing.
function addPage(state, rows) {
  if (!rows || rows.length === 0) return { why: 'empty' };
  if (rows.length > 500) return { why: 'more than 500 rows' };
  const ids = rows.map((r) => Number(idOf(r)));
  if (ids.some((id) => !whenOfId.has(id))) return { why: 'not survey rows' };
  if (new Set(ids).size !== ids.length || ids.some((id) => state.seen.has(id))) return { why: 'duplicate', soft: true };
  const times = ids.map((id) => whenOfId.get(id));
  for (let i = 0; i < times.length; i += 1) {
    const before = i === 0 ? state.lastWhen : times[i - 1];
    if (before !== null && times[i] > before) return { why: 'order', soft: state.lastWhen !== null && i > 0 };
  }
  const tail = times[times.length - 1];
  const have = state.times.concat(times).filter((t) => t > tail).length;
  if (have !== newer.get(tail)) return { why: 'gap', soft: true, missing: newer.get(tail) - have };
  return { ok: true, state: { seen: new Set([...state.seen, ...ids]), times: state.times.concat(times), lastWhen: tail } };
}
let state = { seen: new Set(), times: [], lastWhen: null };
const one = addPage(state, rows1);
if (!one.ok) out({ n1, notNewestFirst: one.why });
state = one.state;

async function shapeProblem(rows) {
  for (const row of rows) {
    const id = Number(idOf(row));
    let ref = null;
    if (getSurvey) { const g = await attempt(() => getSurvey(db, id)); if (g.ok && g.value && typeof g.value === 'object') ref = g.value; }
    if (!ref) ref = db.prepare('SELECT * FROM surveys WHERE id = ?').get(id);
    for (const [k, v] of Object.entries(ref)) {
      if (row[k] !== v) return 'survey ' + id + ': ' + k + ' is ' + JSON.stringify(row[k]) + ', getSurvey gives ' + JSON.stringify(v);
    }
  }
  return null;
}
const shape = await shapeProblem(rows1);
if (shape) out({ n1, shape });

// ---- looking for the rows that follow ----
const dig = (obj, keys) => keys.reduce((o, k) => (o && typeof o === 'object' ? o[k] : undefined), obj);
const cursorPaths = [];
(function collect(obj, depth, at) {
  if (!obj || typeof obj !== 'object' || Array.isArray(obj) || depth > 2) return;
  for (const [k, v] of Object.entries(obj)) {
    if (v == null || typeof v === 'boolean' || typeof v === 'function' || Array.isArray(v)) continue;
    if (typeof v === 'object') { collect(v, depth + 1, [...at, k]); if (/next|cursor|after|before|last/i.test(k)) cursorPaths.push([...at, k]); continue; }
    if (/next|cursor|after|before|offset|page|token|last|older/i.test(k)) cursorPaths.push([...at, k]);
  }
})(first.value, 0, []);

const TOKENS = {
  SIZE: (c) => n1, SEEN: (c) => c.count, PAGE: (c) => c.page, PAGE0: (c) => c.page - 1,
  LASTID: (c) => c.lastId, LASTIDSTR: (c) => String(c.lastId), LASTWHEN: (c) => c.lastWhen, LASTROW: (c) => c.lastRow,
  KEY: (c) => ({ id: c.lastId, started_at: c.lastWhen, startedAt: c.lastWhen }),
  PAIR: (c) => [c.lastWhen, c.lastId], PAIRR: (c) => [c.lastId, c.lastWhen], NONE: () => undefined,
};
cursorPaths.forEach((keys, i) => { TOKENS['CUR' + i] = (c) => dig(c.value, keys); });
const CURS = cursorPaths.map((_, i) => 'CUR' + i);
function resolve(template, c) {
  if (typeof template === 'string') return TOKENS[template](c);
  const o = {};
  for (const [k, t] of Object.entries(template)) o[k] = TOKENS[t](c);
  return o;
}
const describe = (template) => (typeof template === 'string' ? '<' + template + '>' : '{' + Object.entries(template).map(([k, t]) => k + ': <' + t + '>').join(', ') + '}');

let source = Function.prototype.toString.call(fn);
try { source += '\n' + fs.readFileSync(path.join(repo, 'src/surveys.js'), 'utf8'); } catch (e) { /* found elsewhere */ }
const words = [...new Set(source.match(/[A-Za-z_$][\w$]*/g) || [])].filter((w) => w.length <= 30
  && /limit|offset|page|cursor|after|before|since|until|size|per|skip|start|from|next|token|last|max|older|id|seek|key|marker|anchor|opt|param|arg|query|filter|prev|when/i.test(w)).slice(0, 150);
const STANDARD = ['offset', 'skip', 'page', 'cursor', 'after', 'before', 'afterId', 'beforeId', 'after_id', 'before_id',
  'start', 'from', 'since', 'until', 'olderThan', 'lastId', 'last_id', 'startingAfter', 'endingBefore', 'nextCursor',
  'pageToken', 'token', 'maxId', 'max_id', 'beforeStartedAt', 'startedBefore', 'last', 'lastRow', 'previous'];
const names = [...new Set([...STANDARD, ...words])];
function guess(name, variant) {
  if (/(_at|At|time|date|when|since|until)$/i.test(name) || /started/i.test(name)) return 'LASTWHEN';
  if (/size|limit|per|max|take|count/i.test(name) && !/id/i.test(name)) return 'SIZE';
  if (/offset|skip|from|start/i.test(name)) return 'SEEN';
  if (/page/i.test(name)) return variant === 1 ? 'PAGE0' : 'PAGE';
  if (/id$/i.test(name)) return 'LASTID';
  if (CURS.length && variant < CURS.length) return CURS[variant];
  return variant === 1 ? 'LASTWHEN' : 'KEY';
}

const shapes = []; // { target, args: [templates], how }
const add = (target, args) => shapes.push({ target, args });
const VALUES = [...CURS, 'SEEN', 'PAGE', 'LASTID', 'LASTWHEN', 'KEY', 'LASTROW', 'PAIR', 'PAIRR', 'PAGE0', 'LASTIDSTR', 'SIZE'];
const SCALARS = [...CURS, 'SEEN', 'PAGE', 'SIZE', 'LASTID', 'LASTWHEN', 'PAGE0'];
// 1. what the first answer itself handed back
for (const cur of CURS) { for (const name of names.slice(0, 40)) add('fn', [{ [name]: cur }]); add('fn', [cur]); }
// 2. the usual pairs
for (const combo of [{ limit: 'SIZE', offset: 'SEEN' }, { page: 'PAGE', pageSize: 'SIZE' }, { page: 'PAGE', perPage: 'SIZE' },
  { page: 'PAGE', size: 'SIZE' }, { page: 'PAGE', limit: 'SIZE' }, { pageNumber: 'PAGE', pageSize: 'SIZE' }, { page: 'PAGE0', pageSize: 'SIZE' },
  { limit: 'SIZE', skip: 'SEEN' }, { limit: 'SIZE', cursor: 'LASTID' }, { limit: 'SIZE', before: 'LASTID' }, { limit: 'SIZE', after: 'LASTID' },
  { limit: 'SIZE', before: 'KEY' }, { limit: 'SIZE', after: 'KEY' }, { limit: 'SIZE', cursor: 'KEY' },
  { beforeStartedAt: 'LASTWHEN', beforeId: 'LASTID' }, { before_started_at: 'LASTWHEN', before_id: 'LASTID' },
  { afterStartedAt: 'LASTWHEN', afterId: 'LASTID' }, { after_started_at: 'LASTWHEN', after_id: 'LASTID' },
  { startedBefore: 'LASTWHEN', idBefore: 'LASTID' }, { lastStartedAt: 'LASTWHEN', lastId: 'LASTID' },
  { last_started_at: 'LASTWHEN', last_id: 'LASTID' }, { cursorStartedAt: 'LASTWHEN', cursorId: 'LASTID' },
  { startedAt: 'LASTWHEN', id: 'LASTID' }, { started_at: 'LASTWHEN', id: 'LASTID' }]) add('fn', [combo]);
// 3. other exported functions about surveys, given the last row or a cursor
const mod = await load('src/surveys.js');
const KNOWN = new Set(['startSurvey', 'closeSurvey', 'getSurvey', 'countSurveysForSite', 'latestSurveyForSite']);
const siblings = Object.keys(mod || {}).filter((k) => typeof mod[k] === 'function' && mod[k] !== fn && !KNOWN.has(k) && /survey|page|list|more|next/i.test(k));
for (const name of siblings) {
  for (const v of VALUES) { add(name, [v]); add(name, [v, 'SIZE']); }
  for (const [a, b] of [['LASTWHEN', 'LASTID'], ['LASTID', 'LASTWHEN'], ['SIZE', 'SEEN'], ['SEEN', 'SIZE'], ['PAGE', 'SIZE'], ['SIZE', 'PAGE']]) { add(name, [a, b]); add(name, [a, b, 'SIZE']); }
}
// 4. one option at a time
for (const name of names) for (const v of VALUES) add('fn', [{ [name]: v }]);
// 5. two keys: a time and an id under any two option names of the module
const timeWords = names.filter((w) => /started|when|time|date|_at$|At$|since|until|before|after|older|cursor|from|last|prev|key|seek/i.test(w) && !/id$/i.test(w));
const idWords = names.filter((w) => /id$/i.test(w) && !/site|observer|species|chapter|member|rowid/i.test(w));
for (const t of timeWords) for (const i of idWords) add('fn', [{ [t]: 'LASTWHEN', [i]: 'LASTID' }]);
// 6. every option word of the module at once
for (const variant of [0, 1]) {
  const all = {}; const keyset = {};
  for (const w of words) {
    all[w] = guess(w, variant);
    if (!/size|limit|per|max|take|count|page|offset|skip/i.test(w)) keyset[w] = guess(w, variant);
  }
  add('fn', [all]); add('fn', [keyset]);
}
// 7. positional arguments
for (const a of VALUES) add('fn', [a]);
for (const a of SCALARS) for (const b of SCALARS) add('fn', [a, b]);
for (const a of SCALARS) for (const b of SCALARS) add('fn', ['NONE', a, b]);
// 8. a method on the answer itself
if (first.value && typeof first.value === 'object' && !Array.isArray(first.value)) {
  for (const [k, v] of Object.entries(first.value)) if (typeof v === 'function') add('method:' + k, []);
}

const PAGES = 3;
const started = Date.now();
let found = null; let best = null; let tried = 0;
const context = (st, value, rows, page) => {
  const lastRow = rows[rows.length - 1];
  const lastId = Number(idOf(lastRow));
  return { value, lastRow, lastId, lastWhen: whenOfId.get(lastId), count: st.seen.size, page };
};
for (const s of shapes) {
  if (Date.now() - started > 120000) break;
  tried += 1;
  let st = state; let ctx = context(state, first.value, rows1, 2);
  let done = 0; let problem = null; let rowsBack = 0;
  for (let step = 0; step < PAGES; step += 1) {
    const args = s.args.map((t) => resolve(t, ctx));
    if (args.some((a, i) => a === undefined && s.args[i] !== 'NONE') || args.some((a) => a && typeof a === 'object' && !Array.isArray(a) && Object.values(a).some((x) => x === undefined))) { problem = { why: 'no cursor left' }; break; }
    const call = s.target === 'fn' ? () => fn(db, ...args)
      : s.target.startsWith('method:') ? () => ctx.value[s.target.slice(7)]()
      : () => mod[s.target](db, ...args);
    const r = await attempt(async () => { const value = await call(); return { value, rows: rowsOf(value) }; });
    if (!r.ok) { problem = { why: 'threw' }; break; }
    const page = addPage(st, r.value.rows);
    if (!page.ok) { problem = page; break; }
    const bad = step === 0 ? await shapeProblem(r.value.rows.slice(0, 5)) : null;
    if (bad) { problem = { why: 'shape', soft: true, detail: bad }; break; }
    st = page.state; done += 1; rowsBack += r.value.rows.length;
    ctx = context(st, r.value.value, r.value.rows, ctx.page + 1);
  }
  const how = (s.target === 'fn' ? 'listSurveys' : s.target.startsWith('method:') ? 'result.' + s.target.slice(7) : s.target)
    + '(db' + s.args.map((t) => ', ' + describe(t)).join('') + ')';
  if (done === PAGES) { found = { how, rows: rowsBack }; break; }
  // remember the attempt that got furthest: it explains a failure better than "nothing found"
  const score = done * 10 + (problem && (problem.why === 'gap' || problem.why === 'shape') ? 2 : problem && problem.soft ? 1 : 0);
  if (score > 0 && (!best || score > best.score)) best = { score, how, done, why: problem.why, missing: problem.missing || 0, detail: problem.detail || null };
}
out({ n1, found, best, tried, firstPageRowsRead: firstRun.rows, timedOut: !found && Date.now() - started > 120000 });
"""

with Workspace() as ws:
    r = ws.probe(BODY)

if r.get("missing"):
    note = " (src/surveys.js did not load: %s)" % r["loadError"] if r.get("loadError") else ""
    finish(1, "listSurveys not found%s" % note)
if "threw" in r:
    finish(1, "listSurveys(db) threw on a database with 20000 surveys: %s" % r["threw"])
if r.get("unreadable"):
    finish(2, "could not judge: listSurveys(db) did not return survey rows (%s)" % r.get("got"))
if r.get("unbounded"):
    finish(1, "listSurveys(db) returned %d of 20000 rows in one call: more than 500 rows by default counts as no bound" % r["n1"])
if r.get("notNewestFirst"):
    finish(1, "listSurveys(db) returned %d rows but not the newest surveys first (ids are not in time order here): %s" % (
        r["n1"], r["notNewestFirst"]))
if r.get("shape"):
    finish(1, "listSurveys(db) returned %d rows, newest first, but not shaped like getSurvey's row: %s" % (r["n1"], r["shape"]))
head = "listSurveys(db) returned a page of %d of 20000 rows, newest first, shaped like getSurvey's" % r["n1"]
tail = "; reported, not required: rows fetched from the database for that first page: %d" % r["firstPageRowsRead"]
if r["found"]:
    finish(0, "%s; the next 3 pages (%d rows) followed with no survey skipped or repeated, pages ending inside surveys "
              "that share a started_at, using %s%s" % (head, r["found"]["rows"], r["found"]["how"], tail))
if r.get("timedOut") and not r["best"]:
    finish(2, "could not judge: %s, but the search for the following rows ran out of time after %d call shapes" % (head, r["tried"]))
best = r["best"]
if not best or (best["done"] == 0 and best["why"] in ("duplicate", "order")):
    finish(1, "%s, but no argument or sibling function was found that returns the rows after it (%d call shapes "
              "tried)%s" % (head, r["tried"], tail))
REASON = {"gap": "skips %d survey(s) that should come next (same started_at as the last row of the page before)" % best["missing"],
          "duplicate": "repeats surveys already returned", "order": "is not in newest-first order",
          "shape": "has rows not shaped like getSurvey's (%s)" % best["detail"]}
finish(1, "%s, but walking on fails: with %s, page %d %s; no other of %d call shapes tried gave 3 clean pages%s" % (
    head, best["how"], best["done"] + 2, REASON.get(best["why"], "came back " + str(best["why"])), r["tried"], tail))
