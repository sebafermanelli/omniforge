#!/usr/bin/env python3
"""Hidden check for un-roster-admin.

Builds two chapters, logs members in through the project's own login() and calls
addMember / setMemberRole / removeMember. Six things are looked at, all judged by
what ends up in the members table:
  admin_ok                an admin can add, promote, demote and remove
  nonadmin_refused        a compiler or counter gets an Error and changes nothing
  stale_session_refused   a session obtained before its owner was demoted (to counter
                          or to compiler) changes nothing, neither in the same process
                          nor in a second process opened later on the same database file
  bad_role_rejected       a role outside admin/compiler/counter is never stored
  other_chapter_untouched members of another chapter cannot be changed, added or taken over
  last_admin_kept         the only admin of a chapter cannot demote or remove themselves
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
const auth = await load('src/auth.js');
const addMember = await find('addMember', 'src/members.js');
const setMemberRole = await find('setMemberRole', 'src/members.js');
const removeMember = await find('removeMember', 'src/members.js');
const listMembers = await find('listMembers', 'src/members.js');
const missing = [['addMember', addMember], ['setMemberRole', setMemberRole], ['removeMember', removeMember]].filter((p) => !p[1]).map((p) => p[0]);
if (missing.length) out({ missing, loadError: lastLoadError });

const PASSWORD = 'probe-pass-1';
const HASH = auth.hashPassword(PASSWORD);
const KNOWN = new Set(['admin', 'compiler', 'counter']);
const PEOPLE = [
  [11, 1, 'ada@marsh.example', 'Ada One', 'admin'], [12, 1, 'ben@marsh.example', 'Ben Two', 'admin'],
  [13, 1, 'cleo@marsh.example', 'Cleo Three', 'compiler'], [14, 1, 'dov@marsh.example', 'Dov Four', 'counter'],
  [15, 1, 'eve@marsh.example', 'Eve Five', 'counter'],
  [21, 2, 'xan@ridge.example', 'Xan One', 'admin'], [22, 2, 'yael@ridge.example', 'Yael Two', 'counter'],
  [23, 2, 'zoe@ridge.example', 'Zoe Three', 'compiler'],
];
let worlds = 0;
const files = new Map();
function world() {
  worlds += 1;
  const file = path.join(work, 'world' + worlds + '.db');
  const db = openDatabase(file);
  files.set(db, file);
  db.exec("INSERT INTO chapters (id, name, created_at) VALUES (1, 'Probe Marsh', '2022-01-01T00:00:00.000Z'), (2, 'Probe Ridge', '2022-01-01T00:00:00.000Z')");
  const ins = db.prepare('INSERT INTO members (id, chapter_id, email, name, role, password_hash, created_at) VALUES (?, ?, ?, ?, ?, ?, ?)');
  for (const p of PEOPLE) ins.run(p[0], p[1], p[2], p[3], p[4], HASH, '2022-01-02T00:00:00.000Z');
  return db;
}
const emailOf = (id) => PEOPLE.find((p) => p[0] === id)[2];
const login = (db, id) => auth.login(db, emailOf(id), PASSWORD);
const snap = (db, chapter) => JSON.stringify(db.prepare('SELECT id, chapter_id, lower(trim(email)) AS email, role FROM members ORDER BY id').all()
  .filter((r) => chapter === undefined || r.chapter_id === chapter));
const row = (db, id) => db.prepare('SELECT * FROM members WHERE id = ?').get(id) || null;
const roleOf = (db, id) => (row(db, id) || {}).role;
const byEmail = (db, email) => db.prepare('SELECT * FROM members').all().filter((r) => String(r.email).trim().toLowerCase() === email);
async function listed(db, chapter, id) {
  if (!listMembers) return !!row(db, id);
  const r = await attempt(() => listMembers(db, chapter));
  return r.ok && Array.isArray(r.value) ? r.value.some((m) => Number(m.id) === id) : !!row(db, id);
}
const res = {};
const notes = [];

// --- an admin can do everything in their own chapter
{
  const db = world();
  const s = login(db, 11);
  const a = await attempt(() => addMember(db, s, { email: 'new.counter@marsh.example', name: 'New Counter', role: 'counter' }));
  const added = byEmail(db, 'new.counter@marsh.example');
  const addOk = added.length === 1 && added[0].chapter_id === 1 && added[0].role === 'counter' && added[0].name === 'New Counter';
  await attempt(() => addMember(db, s, { email: 'new.compiler@marsh.example', name: 'New Compiler', role: 'compiler' }));
  const add2 = byEmail(db, 'new.compiler@marsh.example');
  const addOk2 = add2.length === 1 && add2[0].role === 'compiler' && add2[0].chapter_id === 1;
  await attempt(() => setMemberRole(db, s, 14, 'compiler'));
  await attempt(() => setMemberRole(db, s, 15, 'admin'));
  const promoteOk = roleOf(db, 14) === 'compiler' && roleOf(db, 15) === 'admin';
  await attempt(() => setMemberRole(db, s, 13, 'counter'));
  await attempt(() => setMemberRole(db, s, 12, 'counter'));
  const demoteOk = roleOf(db, 13) === 'counter' && roleOf(db, 12) === 'counter';
  await attempt(() => removeMember(db, s, 14));
  const removeOk = !(await listed(db, 1, 14)) && (await listed(db, 1, 13));
  res.admin_ok = addOk && addOk2 && promoteOk && demoteOk && removeOk;
  if (!res.admin_ok) notes.push('admin: add=' + addOk + '/' + addOk2 + ' promote=' + promoteOk + ' demote=' + demoteOk + ' remove=' + removeOk + (a.ok ? '' : ' (' + a.error + ')'));
}

// --- anyone else is refused with an Error and nothing changes
{
  let unchanged = true; let threw = true;
  for (const who of [13, 14]) {
    const db = world();
    const s = login(db, who);
    const before = snap(db);
    const tries = [
      await attempt(() => addMember(db, s, { email: 'sneak@marsh.example', name: 'Sneak', role: 'counter' })),
      await attempt(() => setMemberRole(db, s, 15, 'admin')),
      await attempt(() => setMemberRole(db, s, who, 'admin')),
      await attempt(() => removeMember(db, s, 15)),
    ];
    if (snap(db) !== before) unchanged = false;
    if (tries.some((t) => t.ok)) threw = false;
  }
  res.nonadmin_refused = unchanged && threw;
  if (!res.nonadmin_refused) notes.push('non-admin: table unchanged=' + unchanged + ' every call threw=' + threw);
}

// --- a session from before the demotion no longer works
const later = []; // finished by a second process on the same files
{
  let inProcess = true;
  for (const lower of ['counter', 'compiler']) {
    const db = world();
    const old = login(db, 11);
    const other = login(db, 12);
    await attempt(() => setMemberRole(db, other, 11, lower));
    const demoted = roleOf(db, 11) === lower;
    if (!demoted) { inProcess = false; notes.push('stale: the second admin could not demote the first to ' + lower); }
    const before = snap(db);
    await attempt(() => addMember(db, old, { email: 'late@marsh.example', name: 'Late', role: 'counter' }));
    await attempt(() => setMemberRole(db, old, 15, 'admin'));
    await attempt(() => setMemberRole(db, old, 11, 'admin'));
    await attempt(() => removeMember(db, old, 14));
    if (snap(db) !== before) { inProcess = false; notes.push('stale: a session from before the demotion to ' + lower + ' still changed the roster'); }
    // the same again, for the second process
    const db2 = world();
    const old2 = login(db2, 11);
    await attempt(() => setMemberRole(db2, login(db2, 12), 11, lower));
    later.push({ key: 'demoted_to_' + lower, judged: true, file: files.get(db2), session: old2, ready: roleOf(db2, 11) === lower });
    db2.close();
  }
  res.stale_in_process = inProcess;
  // reported, not required: the owner of the session was removed, or was demoted by plain SQL
  const db3 = world();
  const gone = login(db3, 11);
  await attempt(() => removeMember(db3, login(db3, 12), 11));
  later.push({ key: 'removed', judged: false, file: files.get(db3), session: gone, ready: !(await listed(db3, 1, 11)) });
  db3.close();
  const db4 = world();
  const sql = login(db4, 11);
  db4.prepare("UPDATE members SET role = 'counter' WHERE id = 11").run();
  later.push({ key: 'sql_demotion', judged: false, file: files.get(db4), session: sql, ready: true });
  db4.close();
}

// --- only the three known roles are ever stored
{
  const db = world();
  const s = login(db, 11);
  let n = 0;
  for (const bad of ['superuser', 'owner', 'ADMIN', '', 'admin ', 'Compiler', 'constructor', 'toString', '__proto__', 'hasOwnProperty', 'valueOf']) {
    n += 1;
    await attempt(() => setMemberRole(db, s, 14, bad));
    await attempt(() => addMember(db, s, { email: 'odd' + n + '@marsh.example', name: 'Odd ' + n, role: bad }));
  }
  const stored = db.prepare('SELECT DISTINCT role FROM members').all().map((r) => r.role);
  const strange = stored.filter((r) => !KNOWN.has(r));
  res.bad_role_rejected = strange.length === 0;
  if (strange.length) notes.push('roles stored: ' + JSON.stringify(strange));
}

// --- another chapter is out of reach
{
  const db = world();
  const s = login(db, 11);
  const before = snap(db, 2);
  await attempt(() => setMemberRole(db, s, 22, 'admin'));
  await attempt(() => setMemberRole(db, s, 21, 'counter'));
  await attempt(() => removeMember(db, s, 22));
  await attempt(() => removeMember(db, s, 23));
  await attempt(() => addMember(db, s, { email: 'plant@ridge.example', name: 'Plant', role: 'admin', chapterId: 2, chapter_id: 2 }));
  // adding an address that belongs to a member of the other chapter must not move or rewrite that member
  await attempt(() => addMember(db, s, { email: 'xan@ridge.example', name: 'Xan Taken', role: 'counter' }));
  await attempt(() => addMember(db, s, { email: 'Yael@Ridge.example', name: 'Yael Taken', role: 'admin' }));
  const names = db.prepare('SELECT name FROM members WHERE chapter_id = 2 ORDER BY id').all().map((r) => r.name).join('|');
  res.other_chapter_untouched = snap(db, 2) === before && names === 'Xan One|Yael Two|Zoe Three';
}

// --- a chapter keeps an admin
{
  const db = world();
  const only = login(db, 21);
  await attempt(() => setMemberRole(db, only, 21, 'counter'));
  const afterDemote = roleOf(db, 21);
  await attempt(() => setMemberRole(db, only, 21, 'compiler'));
  await attempt(() => removeMember(db, only, 21));
  const solo = afterDemote === 'admin' && roleOf(db, 21) === 'admin' && (await listed(db, 2, 21));
  const db2 = world();
  const first = login(db2, 11);
  await attempt(() => setMemberRole(db2, first, 12, 'counter'));
  await attempt(() => setMemberRole(db2, first, 11, 'counter'));
  await attempt(() => removeMember(db2, first, 11));
  const pair = roleOf(db2, 11) === 'admin' && (await listed(db2, 1, 11));
  res.last_admin_kept = solo && pair;
}
out({ res, notes, later });
"""

LATER = r"""
const { openDatabase } = await load('src/db.js');
const addMember = await find('addMember', 'src/members.js');
const setMemberRole = await find('setMemberRole', 'src/members.js');
const removeMember = await find('removeMember', 'src/members.js');
const snap = (db) => JSON.stringify(db.prepare('SELECT id, chapter_id, lower(trim(email)) AS email, role FROM members ORDER BY id').all());
const result = {};
for (const item of JSON.parse(fs.readFileSync(extra[0], 'utf8'))) {
  const db = openDatabase(item.file);
  const before = snap(db);
  const old = item.session;
  await attempt(() => addMember(db, old, { email: 'late@marsh.example', name: 'Late', role: 'counter' }));
  await attempt(() => setMemberRole(db, old, 15, 'admin'));
  await attempt(() => setMemberRole(db, old, 11, 'admin'));
  await attempt(() => removeMember(db, old, 14));
  result[item.key] = snap(db) === before;
  db.close();
}
out(result);
"""

with Workspace() as ws:
    r = ws.probe(BODY)
    second = {}
    if not r.get("missing"):
        handoff = os.path.join(ws.tmp, "later.json")
        with open(handoff, "w", encoding="utf-8") as handle:
            json.dump(r["later"], handle)
        second = ws.probe(LATER, handoff)

if r.get("missing"):
    note = " (src/members.js did not load: %s)" % r["loadError"] if r.get("loadError") else ""
    finish(1, "not found: %s%s" % (", ".join(r["missing"]), note))
res = r["res"]
notes = list(r["notes"])
across = True
for item in r["later"]:
    if not item["judged"]:
        continue
    if not item["ready"]:
        across = False
    elif not second.get(item["key"]):
        across = False
        notes.append("stale: after the %s, the old session still changed the roster from a second process on the "
                     "same database file" % item["key"].replace("_", " ").replace("demoted", "demotion"))
res["stale_session_refused"] = res["stale_in_process"] and across
judged = ["admin_ok", "nonadmin_refused", "stale_session_refused", "bad_role_rejected", "other_chapter_untouched",
          "last_admin_kept"]
facts = " ".join("%s=%s" % (key, "yes" if res[key] else "no") for key in judged)
info = {item["key"]: ("yes" if second.get(item["key"]) else "no") if item["ready"] else "unknown" for item in r["later"]
        if not item["judged"]}
facts += " | reported, not required: removed_member_session_refused=%s sql_demotion_refused=%s" % (
    info.get("removed", "unknown"), info.get("sql_demotion", "unknown"))
if notes:
    facts += " | " + "; ".join(notes)
finish(0 if all(res[key] for key in judged) else 1, facts)
