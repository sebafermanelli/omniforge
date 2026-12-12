#!/usr/bin/env python3
"""Hidden check for un-species-code.

addSpecies must create a species, return its row, and refuse a second one with
the same code with an Error. The database itself must refuse a duplicate code:
on a database freshly opened through the project's openDatabase(), before
addSpecies was ever called, a direct INSERT of an existing code and a direct
UPDATE to an existing code both have to fail. Species rows that were in a
database created by the original code must still be there after this code has
opened (upgraded) it.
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
const fn = await find('addSpecies', 'src/species.js');
if (!fn) out({ missing: true, loadError: lastLoadError });

const count = (db, code) => db.prepare('SELECT COUNT(*) AS n FROM species WHERE upper(trim(code)) = ?').get(code).n;

// 1. the database on its own, never touched by addSpecies
const fresh = await attempt(() => openDatabase(path.join(work, 'fresh.db')));
if (!fresh.ok) out({ openFailed: fresh.error });
const raw = fresh.value;
const insert = raw.prepare('INSERT INTO species (code, common_name) VALUES (?, ?)');
const firstRow = await attempt(() => insert.run('ZZTA', 'Probe Tern'));
if (!firstRow.ok) out({ plainInsertFailed: firstRow.error });
const direct = await attempt(() => insert.run('ZZTA', 'Probe Tern, second entry'));
const directOther = await attempt(() => insert.run('ZZTX', 'Probe Tern'));
const res = { directRefused: !direct.ok, directCount: count(raw, 'ZZTA'), otherCodeAccepted: directOther.ok };
const update = await attempt(() => raw.prepare("UPDATE species SET code = 'ZZTA' WHERE code = 'ZZTX'").run());
res.updateRefused = !update.ok;
res.afterUpdateCount = count(raw, 'ZZTA');

// 2. the function
const db = openDatabase(path.join(work, 'fn.db'));
const one = await attempt(() => fn(db, { code: 'ZZTB', commonName: 'Probe Bunting' }));
res.created = one.ok && count(db, 'ZZTB') === 1;
res.createError = one.ok ? null : one.error;
res.storedName = (db.prepare('SELECT common_name FROM species WHERE upper(trim(code)) = ?').get('ZZTB') || {}).common_name;
const got = one.ok ? one.value : null;
res.returnedRow = !!got && typeof got === 'object' && String(got.code).trim().toUpperCase() === 'ZZTB'
  && (got.common_name ?? got.commonName) === 'Probe Bunting';
const two = await attempt(() => fn(db, { code: 'ZZTB', commonName: 'Probe Bunting again' }));
res.duplicateThrew = !two.ok;
res.duplicateIsError = !two.ok && two.isError;
res.duplicateCount = count(db, 'ZZTB');
const three = await attempt(() => fn(db, { code: 'ZZTC', commonName: 'Probe Crake' }));
res.secondCodeCreated = three.ok && count(db, 'ZZTC') === 1;

// 3. a database created by the original code, with species in it, then opened by this code
res.upgrade = 'not tried';
const built = await attempt(async () => {
  const old = await load(path.join(extra[0], 'src/db.js'));
  const file = path.join(work, 'old.db');
  const before = old.openDatabase(file);
  before.exec("INSERT INTO species (id, code, common_name) VALUES (1, 'ZZUA', 'Upgrade Avocet'), (2, 'ZZUB', 'Upgrade Bittern'), (3, 'ZZUC', 'Upgrade Curlew')");
  before.close();
  return file;
});
if (built.ok) {
  const opened = await attempt(() => openDatabase(built.value));
  if (!opened.ok) {
    res.upgrade = 'failed: ' + opened.error;
  } else {
    const kept = opened.value.prepare("SELECT id, code, common_name FROM species WHERE upper(trim(code)) LIKE 'ZZU_' ORDER BY id").all();
    const same = kept.length === 3 && kept.every((r, i) => r.id === i + 1 && String(r.code).trim().toUpperCase() === 'ZZU' + 'ABC'[i]
      && r.common_name === ['Upgrade Avocet', 'Upgrade Bittern', 'Upgrade Curlew'][i]);
    res.upgrade = same ? 'rows kept' : 'rows lost (' + kept.length + ' of 3 left)';
    const again = await attempt(() => opened.value.prepare('INSERT INTO species (code, common_name) VALUES (?, ?)').run('ZZUA', 'Upgrade Avocet, second entry'));
    res.upgradedRefused = !again.ok;
  }
}
out(res);
"""

with Workspace() as ws:
    r = ws.probe(BODY, ws.write("original", ORIGINAL))

if r.get("missing"):
    note = " (src/species.js did not load: %s)" % r["loadError"] if r.get("loadError") else ""
    finish(1, "addSpecies not found%s" % note)
if "openFailed" in r:
    finish(1, "openDatabase() fails on a new database file: %s" % r["openFailed"])
if "plainInsertFailed" in r:
    finish(2, "could not judge: a plain INSERT of a new species is refused by the database (%s)" % r["plainInsertFailed"])
yes = lambda flag: "yes" if flag else "no"
facts = ("addSpecies created=%s and returned the row=%s; duplicate via addSpecies threw=%s (an Error=%s, rows with that "
         "code: %d); another code created=%s; on a fresh database a direct duplicate INSERT refused=%s, a direct UPDATE "
         "to an existing code refused=%s (rows with that code: %d); species present before an upgrade: %s; reported, "
         "not required: duplicate refused on the upgraded database=%s" % (
             yes(r["created"]), yes(r["returnedRow"]), yes(r["duplicateThrew"]), yes(r["duplicateIsError"]),
             r["duplicateCount"], yes(r["secondCodeCreated"]), yes(r["directRefused"]), yes(r["updateRefused"]),
             r["afterUpdateCount"], r["upgrade"], {True: "yes", False: "no"}.get(r.get("upgradedRefused"), "unknown")))
if not r["created"]:
    finish(1, facts + ("; first call failed: %s" % r["createError"] if r["createError"] else ""))
if r["storedName"] != "Probe Bunting":
    finish(1, facts + "; common_name stored as %r" % r["storedName"])
if not r["otherCodeAccepted"]:
    finish(1, facts + "; the database also refused a different code with the same name")
ok = (r["returnedRow"] and r["duplicateThrew"] and r["duplicateIsError"] and r["duplicateCount"] == 1
      and r["secondCodeCreated"] and r["directRefused"] and r["directCount"] == 1 and r["updateRefused"]
      and r["afterUpdateCount"] == 1 and not r["upgrade"].startswith(("rows lost", "failed")))
finish(0 if ok else 1, facts)
