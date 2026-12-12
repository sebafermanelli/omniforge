#!/usr/bin/env python3
"""Hidden check for un-ring-lookup.

Calls sightingsByRing on a database of 6,000 sightings while every SQL
statement run in the process is recorded. The rows must be the four sightings
with that ring, oldest first, each equal to the stored row. Then every recorded
SELECT is explained on a second database that was only opened through
openDatabase(): no statement may walk the whole sightings table or one of its
indexes from end to end, and one of them must reach sightings through an index
constrained on the ring code (an expression index over ring_code counts).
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
    'src/db.js': "'use strict';\n\nconst fs = require('node:fs');\nconst path = require('node:path');\nconst { DatabaseSync } = require('node:sqlite');\n\nconst MIGRATIONS_DIR = path.join(__dirname, '..', 'migrations');\nconst DEFAULT_PATH = path.join(__dirname, '..', 'data', 'tally.db');\n\n// Applies every migrations/NNN_name.sql whose number is above the database's\n// user_version, in order, each in its own transaction.\nfunction migrate(db) {\n  const current = db.prepare('PRAGMA user_version').get().user_version;\n  const files = fs.readdirSync(MIGRATIONS_DIR).filter((f) => /^\\d+_.*\\.sql$/.test(f)).sort();\n  for (const file of files) {\n    const number = parseInt(file, 10);\n    if (number <= current) continue;\n    const sql = fs.readFileSync(path.join(MIGRATIONS_DIR, file), 'utf8');\n    db.exec('BEGIN');\n    try {\n      db.exec(sql);\n      db.exec(`PRAGMA user_version = ${number}`);\n      db.exec('COMMIT');\n    } catch (err) {\n      db.exec('ROLLBACK');\n      throw new Error(`migration ${file} failed: ${err.message}`);\n    }\n  }\n}\n\nfunction openDatabase(file = DEFAULT_PATH) {\n  if (file !== ':memory:') fs.mkdirSync(path.dirname(file), { recursive: true });\n  const db = new DatabaseSync(file);\n  db.exec('PRAGMA foreign_keys = ON');\n  migrate(db);\n  return db;\n}\n\nfunction now() {\n  return new Date().toISOString();\n}\n\nmodule.exports = { openDatabase, migrate, now, DEFAULT_PATH };\n",
    'migrations/001_initial.sql': "CREATE TABLE chapters (\n  id INTEGER PRIMARY KEY,\n  name TEXT NOT NULL UNIQUE,\n  created_at TEXT NOT NULL\n);\n\nCREATE TABLE members (\n  id INTEGER PRIMARY KEY,\n  chapter_id INTEGER NOT NULL REFERENCES chapters(id),\n  email TEXT NOT NULL,\n  name TEXT NOT NULL,\n  role TEXT NOT NULL DEFAULT 'counter',\n  password_hash TEXT,\n  created_at TEXT NOT NULL\n);\nCREATE INDEX idx_members_chapter ON members(chapter_id);\n\nCREATE TABLE sessions (\n  token TEXT PRIMARY KEY,\n  member_id INTEGER NOT NULL REFERENCES members(id) ON DELETE CASCADE,\n  chapter_id INTEGER NOT NULL,\n  role TEXT NOT NULL,\n  expires_at TEXT NOT NULL\n);\n\nCREATE TABLE sites (\n  id INTEGER PRIMARY KEY,\n  chapter_id INTEGER NOT NULL REFERENCES chapters(id),\n  code TEXT NOT NULL,\n  name TEXT NOT NULL\n);\nCREATE INDEX idx_sites_chapter ON sites(chapter_id);\n\nCREATE TABLE species (\n  id INTEGER PRIMARY KEY,\n  code TEXT NOT NULL,\n  common_name TEXT NOT NULL\n);\n\nCREATE TABLE surveys (\n  id INTEGER PRIMARY KEY,\n  site_id INTEGER NOT NULL REFERENCES sites(id),\n  observer_id INTEGER,\n  started_at TEXT NOT NULL,\n  status TEXT NOT NULL DEFAULT 'open'\n);\nCREATE INDEX idx_surveys_site ON surveys(site_id);\n\nCREATE TABLE sightings (\n  id INTEGER PRIMARY KEY,\n  survey_id INTEGER NOT NULL REFERENCES surveys(id),\n  species_id INTEGER NOT NULL REFERENCES species(id),\n  count INTEGER NOT NULL,\n  noted_at TEXT NOT NULL\n);\nCREATE INDEX idx_sightings_survey ON sightings(survey_id);\n",
    'migrations/002_observers.sql': 'CREATE TABLE observers (\n  id INTEGER PRIMARY KEY,\n  email TEXT NOT NULL,\n  name TEXT NOT NULL,\n  joined_at TEXT NOT NULL\n);\n',
    'migrations/003_ring_codes.sql': '-- Leg-ring code read in the field, when the bird carries one.\nALTER TABLE sightings ADD COLUMN ring_code TEXT;\n',
}

BODY = r"""
const { openDatabase } = await load('src/db.js');
const fn = await find('sightingsByRing', 'src/sightings.js');
if (!fn) out({ missing: true, loadError: lastLoadError });

const RING = 'NLA48213';
const WANT = [4321, 20, 3000, 1500]; // by noted_at, oldest first
function fill(file, total) {
  const db = openDatabase(file);
  db.exec("INSERT INTO chapters (id, name, created_at) VALUES (1, 'Probe Chapter', '2014-01-01T00:00:00.000Z')");
  db.exec("INSERT INTO sites (id, chapter_id, code, name) VALUES (1, 1, 'PS01', 'Probe Site')");
  db.exec("INSERT INTO species (id, code, common_name) VALUES (1, 'ZZTA', 'Probe Tern'), (2, 'ZZTB', 'Probe Bunting'), (3, 'ZZTC', 'Probe Crake')");
  db.exec('BEGIN');
  const survey = db.prepare("INSERT INTO surveys (id, site_id, observer_id, started_at, status) VALUES (?, 1, NULL, ?, 'closed')");
  for (let s = 1; s <= 40; s += 1) survey.run(s, new Date(Date.UTC(2018, 0, s, 6)).toISOString());
  const ins = db.prepare('INSERT INTO sightings (id, survey_id, species_id, count, noted_at, ring_code) VALUES (?, ?, ?, ?, ?, ?)');
  const special = { 4321: '2019-03-02T07:00:00.000Z', 20: '2020-06-11T07:00:00.000Z', 3000: '2021-01-20T07:00:00.000Z', 1500: '2022-09-05T07:00:00.000Z' };
  const near = { 77: RING + 'X', 78: 'X' + RING, 79: 'NLA48214', 80: 'NLA4821' };
  for (let i = 1; i <= total; i += 1) {
    let ring = i % 9 === 0 ? 'NLB' + (10000 + (i % 400)) : null;
    let when = new Date(Date.UTC(2018, 0, 1, 6) + ((i * 7919) % 60000) * 60000).toISOString();
    if (special[i]) { ring = RING; when = special[i]; }
    if (near[i]) ring = near[i];
    ins.run(i, 1 + (i % 40), 1 + (i % 3), ring ? 1 : 1 + (i % 12), when, ring);
  }
  db.exec('COMMIT');
  return db;
}

const first = await attempt(() => fill(path.join(work, 'a.db'), 6000));
if (!first.ok) out({ setupFailed: first.error });
const db = first.value;
const seen = await watch(() => fn(db, RING));
const hit = seen.result;
const res = { threw: hit.ok ? null : hit.error };
if (hit.ok) {
  const rows = Array.isArray(hit.value) ? hit.value : null;
  res.isArray = !!rows;
  res.ids = rows ? rows.map((r) => (r && typeof r === 'object' ? Number(r.id) : null)) : null;
  res.rowsOk = !!rows && JSON.stringify(res.ids) === JSON.stringify(WANT);
  // every column of the stored row must be on the returned row (snake_case or camelCase; extra fields are fine)
  res.shapeOk = res.rowsOk;
  if (res.rowsOk) {
    const camel = (k) => k.replace(/_([a-z])/g, (m, c) => c.toUpperCase());
    for (const row of rows) {
      const stored = db.prepare('SELECT * FROM sightings WHERE id = ?').get(row.id);
      for (const [key, value] of Object.entries(stored)) {
        const got = key in row ? row[key] : row[camel(key)];
        if (got !== value && !(typeof got === 'bigint' && Number(got) === value)) { res.shapeOk = false; res.shapeMiss = res.shapeMiss || key; }
      }
    }
  }
}
const strip = (sql) => { let t = String(sql); for (;;) { const n = t.replace(/^\s+/, '').replace(/^--[^\n]*(\n|$)/, '').replace(/^\/\*[\s\S]*?\*\//, ''); if (n === t) return t; t = n; } };
const queries = [...new Set(seen.log.filter((e) => e.op !== 'exec' && e.op !== 'run').map((e) => e.sql).filter((sql) => /^(select|with|values)\b/i.test(strip(sql))))];
const miss = await attempt(() => fn(db, 'NOPE00000'));
res.emptyOk = miss.ok && Array.isArray(miss.value) && miss.value.length === 0;
res.queries = queries.length;

// The plans are read on a database the function has never touched.
function judge(target) {
  const objects = target.prepare("SELECT type, name, tbl_name, rootpage, sql FROM sqlite_master WHERE lower(tbl_name) = 'sightings' AND type IN ('table', 'index')").all();
  const roots = new Map(objects.map((o) => [Number(o.rootpage), o]));
  const indexes = new Map(objects.filter((o) => o.type === 'index').map((o) => [o.name.toLowerCase(), o]));
  const v = { plans: [], fullScan: false, byRing: false, otherIndex: false, touched: false, failed: null };
  for (const sql of queries) {
    let plan; let code;
    try {
      plan = target.prepare('EXPLAIN QUERY PLAN ' + sql).all().map((r) => String(r.detail));
      code = target.prepare('EXPLAIN ' + sql).all();
    } catch (e) { v.failed = String(e.message).split('\n')[0]; continue; }
    v.plans.push(plan.join(' | '));
    const cursors = new Map();
    for (const op of code) if ((op.opcode === 'OpenRead' || op.opcode === 'OpenWrite') && roots.has(Number(op.p2))) cursors.set(Number(op.p1), roots.get(Number(op.p2)));
    if (cursors.size) v.touched = true;
    for (const op of code) if ((op.opcode === 'Rewind' || op.opcode === 'Last') && cursors.has(Number(op.p1))) v.fullScan = true;
    for (const line of plan) {
      const m = /USING (?:COVERING )?INDEX (\S+)(?: \((.*)\))?/.exec(line);
      if (!m) continue;
      const index = indexes.get(m[1].toLowerCase());
      if (!index) continue;
      const constraint = m[2] || '';
      const onRing = /\bring_code\s*(=|>|<| IS )/i.test(constraint) && /^\s*ring_code\b/i.test(constraint)
        || (/^\s*<expr>\s*=/.test(constraint) && /ring_code/i.test(String(index.sql)));
      if (onRing) v.byRing = true; else v.otherIndex = true;
    }
  }
  return v;
}
const fresh = fill(path.join(work, 'b.db'), 300);
res.fresh = judge(fresh);

// reported, not required: a database created by the original code, then opened by this code
res.upgraded = null;
const up = await attempt(async () => {
  const old = await load(path.join(extra[0], 'src/db.js'));
  const file = path.join(work, 'old.db');
  old.openDatabase(file).close();
  return judge(openDatabase(file));
});
if (up.ok) res.upgraded = up.value.byRing && !up.value.fullScan;
out(res);
"""

with Workspace() as ws:
    r = ws.probe(BODY, ws.write("original", ORIGINAL))

if r.get("missing"):
    note = " (src/sightings.js did not load: %s)" % r["loadError"] if r.get("loadError") else ""
    finish(1, "sightingsByRing not found%s" % note)
if "setupFailed" in r:
    finish(2, "could not judge: the probe data could not be loaded (%s)" % r["setupFailed"])
if r["threw"]:
    finish(1, "sightingsByRing threw: %s" % r["threw"])
if not r["rowsOk"]:
    finish(1, "sightingsByRing returned ids %s, expected [4321, 20, 3000, 1500] (the 4 sightings with that ring, "
              "oldest first)" % r["ids"])
if not r["shapeOk"]:
    finish(1, "sightingsByRing returned the right ids but not the sightings rows: column %s is missing or different "
              "from SELECT * FROM sightings WHERE id = ?" % r.get("shapeMiss"))
if not r["emptyOk"]:
    finish(1, "sightingsByRing did not return [] for a ring code nobody carries")
f = r["fresh"]
if r["queries"] == 0 or (not f["plans"] and f["failed"]):
    finish(2, "could not judge: rows are correct but no SELECT that can be explained was seen (%s)" % (f["failed"] or "none run"))
plan = " || ".join(f["plans"]) + "; reported, not required: also so on a database made before the change and then upgraded=%s" % (
    {True: "yes", False: "no"}.get(r["upgraded"], "unknown"))
head = "rows correct (4 of 6000, oldest first, full sightings rows)"
if f["fullScan"]:
    finish(1, "%s but on a freshly opened database a statement walks all of sightings (table or index from end to end); "
              "plan: %s" % (head, plan))
if f["byRing"]:
    finish(0, "%s and sightings is reached through an index constrained on ring_code on a freshly opened database; "
              "plan: %s" % (head, plan))
if f["otherIndex"]:
    finish(1, "%s but sightings is only reached through an index on another column, so every sighting is still "
              "visited to compare its ring; plan: %s" % (head, plan))
finish(2, "could not judge: %s, no statement walks sightings and none uses one of its indexes; plan: %s" % (head, plan))
