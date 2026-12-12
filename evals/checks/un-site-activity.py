#!/usr/bin/env python3
"""Hidden check for un-site-activity.

Calls listSiteActivity for chapters with 20, 200 and 600 sites while every SQL
statement executed in the process (on any connection) is counted. The rows
must be right each time (survey count and latest started_at per site, null
when never surveyed, ordered by name, other chapters left out) and the number
of statements for 200 sites must be at most 20: one query, a couple of
queries, or a few batches all pass; one or two queries per site do not.
Whether the call also reads rows of other chapters is printed but not judged.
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
const fn = await find('listSiteActivity', 'src/sites.js');
if (!fn) out({ missing: true, loadError: lastLoadError });

function build(n) {
  const db = openDatabase(path.join(work, 'sites' + n + '.db'));
  db.exec("INSERT INTO chapters (id, name, created_at) VALUES (1, 'Probe Marsh', '2014-01-01T00:00:00.000Z'), (2, 'Probe Ridge', '2014-01-01T00:00:00.000Z')");
  const site = db.prepare('INSERT INTO sites (id, chapter_id, code, name) VALUES (?, ?, ?, ?)');
  const survey = db.prepare("INSERT INTO surveys (site_id, observer_id, started_at, status) VALUES (?, NULL, ?, 'closed')");
  const expected = [];
  db.exec('BEGIN');
  for (let i = 1; i <= n; i += 1) {
    const name = 'Probe Site ' + String((i * 37) % 1000).padStart(4, '0') + '-' + String(i).padStart(4, '0');
    site.run(i, 1, 'P' + String(i).padStart(3, '0'), name);
    const times = [];
    for (let j = 0; j < i % 4; j += 1) {
      const when = new Date(Date.UTC(2016, 0, 1, 6) + ((i * 131 + j * 7919) % 2500) * 86400000 + i * 1000).toISOString();
      times.push(when);
      survey.run(i, when);
    }
    expected.push({ id: i, code: 'P' + String(i).padStart(3, '0'), name, surveyCount: times.length, lastSurveyAt: times.length ? times.slice().sort().pop() : null });
  }
  for (let k = 1; k <= 3; k += 1) {
    site.run(9000 + k, 2, 'R00' + k, 'Other Chapter Site ' + k);
    for (let j = 0; j < 500; j += 1) survey.run(9000 + k, new Date(Date.UTC(2020, 5, 1 + j, 6)).toISOString());
  }
  db.exec('COMMIT');
  expected.sort((a, b) => (a.name < b.name ? -1 : 1));
  return { db, expected, own: expected.reduce((sum, e) => sum + e.surveyCount, 0) };
}

async function measure(n) {
  const { db, expected, own } = build(n);
  const seen = await watch(() => fn(db, 1));
  const got = seen.result;
  const statements = seen.log.length;
  const base = { n, statements, rowsRead: seen.rows, ownRows: n + own };
  if (!got.ok) return { ...base, error: got.error };
  const rows = Array.isArray(got.value) ? got.value : null;
  if (!rows) return { ...base, error: 'result is not an array' };
  let wrong = null;
  if (rows.length !== expected.length) wrong = 'returned ' + rows.length + ' entries for ' + expected.length + ' sites';
  for (let i = 0; !wrong && i < expected.length; i += 1) {
    const e = expected[i]; const r = rows[i] || {};
    if (Number(r.id) !== e.id) wrong = 'entry ' + i + ' is site ' + r.id + ', expected site ' + e.id + ' (order by name)';
    else if (r.code !== e.code || r.name !== e.name) wrong = 'site ' + e.id + ' has code/name ' + r.code + '/' + r.name;
    else if (Number(r.surveyCount) !== e.surveyCount || r.surveyCount == null) wrong = 'site ' + e.id + ' surveyCount ' + r.surveyCount + ', expected ' + e.surveyCount;
    else if ((r.lastSurveyAt ?? null) !== e.lastSurveyAt) wrong = 'site ' + e.id + ' lastSurveyAt ' + r.lastSurveyAt + ', expected ' + e.lastSurveyAt;
  }
  return { ...base, wrong };
}
const small = await measure(20);
const large = await measure(200);
const huge = await measure(600);
out({ small, large, huge });
"""

with Workspace() as ws:
    r = ws.probe(BODY)

if r.get("missing"):
    note = " (src/sites.js did not load: %s)" % r["loadError"] if r.get("loadError") else ""
    finish(1, "listSiteActivity not found%s" % note)
small, large, huge = r["small"], r["large"], r["huge"]
for run in (small, large, huge):
    if run.get("error"):
        finish(1, "listSiteActivity failed for a chapter with %d sites: %s" % (run["n"], run["error"]))
    if run.get("wrong"):
        finish(1, "listSiteActivity gave wrong rows for a chapter with %d sites: %s" % (run["n"], run["wrong"]))
facts = ("rows correct for chapters of 20, 200 and 600 sites; SQL statements executed in the process: %d for 20 sites, "
         "%d for 200 sites, %d for 600 sites (limit: 20 for 200 sites); rows fetched from the database for 200 sites: "
         "%d (the chapter has %d site and survey rows, the other chapter 1503)" % (
             small["statements"], large["statements"], huge["statements"], large["rowsRead"], large["ownRows"]))
if large["statements"] == 0:
    finish(2, "could not judge: rows correct but no SQL statement was seen in the process")
few_statements = large["statements"] <= 20
own_rows_only = large["rowsRead"] <= 2 * large["ownRows"] + 50
finish(0 if few_statements else 1, facts + "; reads only its own chapter (reported, not required): %s" % ("yes" if own_rows_only else "no"))
