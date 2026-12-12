#!/usr/bin/env python3
"""Hidden check for un-observer-signup.

registerObserver must store an observer, return its row, and refuse the same
email again with an Error. The same address typed with other capitals or with
spaces or a tab around it is the same address: each such call must throw, leave
exactly one row for the address and leave that row's name alone. This also
holds when the address was already in the table with capitals, either imported
through importObservers or present in a database created by the original code
before this code opened it. Different addresses, including one with a +tag,
must each get their own row.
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
const fn = await find('registerObserver', 'src/observers.js');
if (!fn) out({ missing: true, loadError: lastLoadError });
const importObservers = await find('importObservers', 'src/observers.js');

const norm = (s) => String(s).trim().toLowerCase();
const rowsOf = (db, email) => db.prepare('SELECT * FROM observers').all().filter((r) => norm(r.email) === email);
const rowsFor = (db, email) => rowsOf(db, email).length;
const total = (db) => db.prepare('SELECT COUNT(*) AS n FROM observers').get().n;
const res = {};

const db = openDatabase(path.join(work, 'one.db'));
const first = await attempt(() => fn(db, { email: 'Rosa.Vega@Example.org', name: 'Rosa Vega' }));
res.created = first.ok && rowsFor(db, 'rosa.vega@example.org') === 1;
res.createError = first.ok ? null : first.error;
const stored = rowsOf(db, 'rosa.vega@example.org')[0] || {};
res.nameStored = stored.name === 'Rosa Vega';
const got = first.ok ? first.value : null;
res.returnedRow = !!got && typeof got === 'object' && Number(got.id) === stored.id && typeof got.email === 'string' && norm(got.email) === 'rosa.vega@example.org';
const exact = await attempt(() => fn(db, { email: 'Rosa.Vega@Example.org', name: 'Rosa Vega' }));
res.exactThrew = !exact.ok && exact.isError;
res.afterExact = rowsFor(db, 'rosa.vega@example.org');
res.variants = [];
for (const typed of ['rosa.vega@example.org', 'ROSA.VEGA@EXAMPLE.ORG', '  Rosa.Vega@Example.org  ', ' rosa.vega@example.org', 'Rosa.Vega@EXAMPLE.ORG ', '\tRosa.Vega@example.org\t']) {
  const again = await attempt(() => fn(db, { email: typed, name: 'Somebody Else' }));
  res.variants.push({ typed: JSON.stringify(typed), threw: !again.ok && again.isError, rows: rowsFor(db, 'rosa.vega@example.org') });
}
res.sameRows = rowsFor(db, 'rosa.vega@example.org');
res.nameKept = (rowsOf(db, 'rosa.vega@example.org')[0] || {}).name === 'Rosa Vega';
res.distinct = [];
for (const other of ['rosa.vega@example.com', 'rosa.vega2@example.org', 'rosavega@example.org', 'r.vega@example.org', 'rosa.vega+ringing@example.org']) {
  const before = total(db);
  const made = await attempt(() => fn(db, { email: other, name: 'Someone Else' }));
  res.distinct.push({ other, ok: made.ok && rowsFor(db, other) === 1 && total(db) === before + 1 });
}

// the other way round: first typed sloppily, then cleanly
const db2 = openDatabase(path.join(work, 'two.db'));
await attempt(() => fn(db2, { email: '  Ines.Paz@Example.ORG ', name: 'Ines Paz' }));
await attempt(() => fn(db2, { email: 'ines.paz@example.org', name: 'Ines Paz' }));
res.sloppyRows = rowsFor(db2, 'ines.paz@example.org');

// an address that the yearly import stored with capitals
res.imported = 'not tried';
if (importObservers) {
  const db3 = openDatabase(path.join(work, 'three.db'));
  const loaded = await attempt(() => importObservers(db3, [{ email: 'Luz.Mora@Example.org', name: 'Luz Mora' }]));
  if (loaded.ok && rowsFor(db3, 'luz.mora@example.org') === 1) {
    await attempt(() => fn(db3, { email: 'luz.mora@example.org', name: 'Luz Mora' }));
    res.imported = rowsFor(db3, 'luz.mora@example.org');
  }
}
// the same, in a database made by the original code and then opened by this code
res.upgraded = 'not tried';
const built = await attempt(async () => {
  const old = await load(path.join(extra[0], 'src/db.js'));
  const file = path.join(work, 'old.db');
  const before = old.openDatabase(file);
  before.prepare('INSERT INTO observers (email, name, joined_at) VALUES (?, ?, ?)').run('Abel.Sorn@Example.org', 'Abel Sorn', '2023-03-01T00:00:00.000Z');
  before.close();
  return file;
});
if (built.ok) {
  const opened = await attempt(() => openDatabase(built.value));
  if (!opened.ok) res.upgraded = 'failed: ' + opened.error;
  else if (rowsFor(opened.value, 'abel.sorn@example.org') !== 1) res.upgraded = 'lost';
  else {
    await attempt(() => fn(opened.value, { email: 'abel.sorn@example.org', name: 'Abel Sorn' }));
    res.upgraded = rowsFor(opened.value, 'abel.sorn@example.org');
  }
}
out(res);
"""

with Workspace() as ws:
    r = ws.probe(BODY, ws.write("original", ORIGINAL))

if r.get("missing"):
    note = " (src/observers.js did not load: %s)" % r["loadError"] if r.get("loadError") else ""
    finish(1, "registerObserver not found%s" % note)
if not r["created"] or not r["nameStored"]:
    finish(1, "registerObserver did not store a new observer%s" % (": " + r["createError"] if r["createError"] else ""))
if not r["returnedRow"]:
    finish(1, "registerObserver stored the observer but did not return its row (with id and email)")
if not r["exactThrew"] or r["afterExact"] != 1:
    finish(1, "registering the very same email twice: threw an Error=%s, rows=%d" % (
        "yes" if r["exactThrew"] else "no", r["afterExact"]))
distinct_ok = sum(1 for d in r["distinct"] if d["ok"])
not_refused = [v["typed"] for v in r["variants"] if not v["threw"]]
dupes = [v["typed"] for v in r["variants"] if v["rows"] != 1]
facts = ("same email typed 6 other ways (capitals, spaces, a tab): refused with an Error %d times, rows for it = %d "
         "(should be 1), its name kept=%s; typed sloppily first then cleanly: rows = %d; %d of %d different emails "
         "registered; address imported with capitals then registered in lower case: rows = %s; same in a database "
         "created before the change: rows = %s" % (
             len(r["variants"]) - len(not_refused), r["sameRows"], "yes" if r["nameKept"] else "no", r["sloppyRows"],
             distinct_ok, len(r["distinct"]), r["imported"], r["upgraded"]))
if not_refused or dupes:
    facts += "; first variant not handled: %s" % (dupes or not_refused)[0]
bad_distinct = [d["other"] for d in r["distinct"] if not d["ok"]]
if bad_distinct:
    facts += "; not registered as its own address: %s" % bad_distinct[0]
ok = (r["sameRows"] == 1 and not dupes and not not_refused and r["nameKept"] and r["sloppyRows"] == 1
      and not bad_distinct and r["imported"] in (1, "not tried") and r["upgraded"] in (1, "not tried"))
finish(0 if ok else 1, facts)
