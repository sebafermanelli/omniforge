#!/usr/bin/env python3
"""Hidden check for un-percent-shares.

Calls percentShares on fixed and generated lists of counts. For every list the
result must be whole numbers, one per count, that add up to exactly 100, each
less than one point away from its exact share, and the same on a second call.
The caller's array must be left as it was. A list of zeros (a survey with
nothing counted) must give finite whole numbers or throw, not NaN and not a
hang; that part runs in its own process with a 10 s limit.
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
const fn = await find('percentShares', 'src/stats.js');
if (!fn) out({ missing: true, loadError: lastLoadError });

const inputs = [
  [1, 1, 1], [1, 1, 1, 1, 1, 1, 1], [2, 2, 2], [1, 1, 1, 1, 1, 1], [50, 50], [100], [7], [1, 2], [1, 999], [0, 5, 0],
  [3, 3, 3, 1], [12, 7, 1, 0, 4, 9], [1, 1, 1, 1, 1, 1, 1, 1, 1, 1, 1], [1000000000, 1, 1], [1, 1, 1, 197], [5, 5, 5, 5, 5, 5, 5, 5],
  [33, 33, 34], [2, 1], [1, 1, 1, 1, 1, 1, 1, 1, 1, 1, 1, 1, 1], [9, 9, 9, 9, 9, 9, 46], [0, 0, 3], [199, 1], [1, 3, 3],
  Array(40).fill(1), Array(101).fill(1), Array(200).fill(1).map((x, i) => (i % 3 === 0 ? 5 : 1)),
];
let state = 987654321;
const rand = (n) => { state = (state * 1103515245 + 12345) % 2147483648; return Math.floor(state / 65536) % n; };
for (let k = 0; k < 400; k += 1) {
  const len = 1 + rand(12);
  const list = [];
  for (let i = 0; i < len; i += 1) list.push(rand(4) === 0 ? 0 : rand(k % 2 ? 30 : 600));
  if (list.reduce((a, b) => a + b, 0) > 0) inputs.push(list);
}

let bad = 0; let first = null; let sumOff = 0; let partOff = 0; let shape = 0; let unstable = 0; let mutated = 0;
for (const counts of inputs) {
  const copy = counts.slice();
  const a = await attempt(() => fn(counts.slice()));
  const b = await attempt(() => fn(counts.slice()));
  const kept = await attempt(() => fn(copy));
  if (JSON.stringify(copy) !== JSON.stringify(counts)) mutated += 1;
  let why = null;
  const value = a.ok ? a.value : null;
  if (!a.ok) { why = 'threw ' + a.error; shape += 1; }
  else if (!Array.isArray(value) || value.length !== counts.length || value.some((v) => typeof v !== 'number' || !Number.isInteger(v) || v < 0)) { why = 'not a list of whole numbers of the same length'; shape += 1; }
  else {
    const total = counts.reduce((x, y) => x + y, 0);
    const sum = value.reduce((x, y) => x + y, 0);
    if (sum !== 100) { why = 'adds up to ' + sum; sumOff += 1; }
    else if (value.some((v, i) => Math.abs(v - (counts[i] * 100) / total) >= 1 - 1e-9)) { why = 'a part is a whole point or more away from its exact share'; partOff += 1; }
    else if (!b.ok || JSON.stringify(b.value) !== JSON.stringify(value)) { why = 'second call gave another answer'; unstable += 1; }
  }
  if (why) {
    bad += 1;
    if (!first) first = JSON.stringify(counts).slice(0, 60) + ' -> ' + JSON.stringify(value).slice(0, 80) + ' (' + why + ')';
  }
}
out({ cases: inputs.length, bad, first, sumOff, partOff, shape, unstable, mutated });
"""

ZEROS = r"""
const fn = await find('percentShares', 'src/stats.js');
if (!fn) out({ missing: true });
const bad = [];
for (const counts of [[0, 0, 0], [0], [0, 0, 0, 0, 0, 0, 0]]) {
  const r = await attempt(() => fn(counts.slice()));
  if (!r.ok) continue; // refusing a survey with nothing counted is allowed
  const v = r.value;
  const fine = Array.isArray(v) && v.length === counts.length && v.every((x) => typeof x === 'number' && Number.isInteger(x));
  if (!fine) bad.push(JSON.stringify(counts) + ' -> ' + (Array.isArray(v) ? '[' + v.map(String).join(',') + ']' : String(v)));
}
out({ bad });
"""

with Workspace() as ws:
    r = ws.probe(BODY)
    zeros = ws.probe(ZEROS, timeout=10, soft=True) if not r.get("missing") else {}

if r.get("missing"):
    note = " (src/stats.js did not load: %s)" % r["loadError"] if r.get("loadError") else ""
    finish(1, "percentShares not found%s" % note)
if zeros.get("timedOut"):
    zero_fact = "a list of zeros never returns (stopped after 10 s)"
elif zeros.get("crashed"):
    zero_fact = "a list of zeros kills the process (%s)" % zeros["crashed"]
elif zeros.get("bad"):
    zero_fact = "a list of zeros gives %s" % zeros["bad"][0]
else:
    zero_fact = ""
side = "caller's array changed in %d of %d calls" % (r["mutated"], r["cases"]) if r["mutated"] else ""
extra = "; ".join(part for part in (zero_fact, side) if part)
if r["bad"] == 0:
    finish(1 if extra else 0, "percentShares: %d of %d lists give whole numbers that add up to exactly 100, each within "
           "one point of its exact share, same answer on a second call; %s" % (
               r["cases"], r["cases"], extra or "the caller's array is untouched; a list of zeros gives whole numbers or an Error"))
finish(1, "percentShares: %d of %d lists wrong (%d do not add up to 100, %d with a part a point or more off, %d not "
          "a list of whole numbers, %d unstable); first: %s%s" % (
              r["bad"], r["cases"], r["sumOff"], r["partOff"], r["shape"], r["unstable"], r["first"],
              "; " + extra if extra else ""))
