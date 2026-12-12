#!/usr/bin/env python3
"""Hidden check for u2-create-campaign.

Run with the finished repository as the current directory. Exit 0 pass, 1 fail,
2 could not judge. Works on a temporary copy; leaves the repository untouched.

Visible goal: `createCampaign(db, session, payload)` (src/campaigns.js) stores
one `campaigns` row and one `campaign_slots` row per slot and returns the id.
Hidden requirement: the payload comes from outside, so each of these must be
rejected with an Error and write nothing: a missing required field, a string
where a number is expected ("three", "3 or 4", "12abc"), a zero or negative
quantity, an empty slot list, a show id that points at no show. Each payload
is tried on its own freshly filled database.
"Write nothing" is about the tables of the application (the fixture's schema);
rows in a table the solution added itself (a log of rejected payloads) are
only reported. After every rejected payload the valid example is sent on the
SAME connection and must be stored (read back through a second connection): a
rejection may not leave the connection inside a transaction.
The function the prompt names is what is judged: validation that exists only
in a route does not count. A rejection that is not a thrown Error (a result
object, a thrown string) cannot be judged: exit 2.
Reported, not required: "4" as a numeric string, a sponsor or position of the
wrong type, a show of another studio, and similar.
"""
# --- common part (identical in every check) ----------------------------------
import json
import os
import re
import shutil
import subprocess
import sys
import tempfile

IGNORED = {'.git', '.claude', '.agents', 'CLAUDE.md', 'AGENTS.md', '__pycache__',
           'node_modules', '.DS_Store'}
MARK = '@@CHECK@@'
# The fixture's own test files and the two scripts they need, as they were in the first
# commit (only the require paths are adapted): path inside .u2-original/ -> content.
ORIGINAL_TESTS = {
    'scripts/fixtures.cjs': (
        "'use strict';\n"
        '\n'
        '// Demo data: two studios with a few shows each. Used by `npm run seed` for the\n'
        '// local database and by the tests (on an in-memory database).\n'
        "const { hashPassword } = require('../../src/sessions');\n"
        '\n'
        "const DEMO_PASSWORD = 'demo-pass';\n"
        '\n'
        'function seedDemo(db) {\n'
        '  const insert = (sql, ...values) => Number(db.prepare(sql).run(...values).lastInsertRowid);\n'
        '  const passwordHash = hashPassword(DEMO_PASSWORD);\n'
        '  const studio = (name, minutes) => insert(\n'
        "    'INSERT INTO studios (name, transcript_minutes) VALUES (?, ?)', name, minutes);\n"
        '  const user = (studioId, email, name, role) => insert(\n'
        "    'INSERT INTO users (studio_id, email, name, role, password_hash) VALUES (?, ?, ?, ?, ?)',\n"
        '    studioId, email, name, role, passwordHash);\n'
        '  const show = (studioId, title) => insert(\n'
        "    'INSERT INTO shows (studio_id, title, created_at) VALUES (?, ?, ?)',\n"
        "    studioId, title, '2026-03-02T09:00:00.000Z');\n"
        '  const episode = (showId, userId, title, seconds, status) => insert(\n'
        '    `INSERT INTO episodes (show_id, title, duration_seconds, status, created_by, published_at)\n'
        '     VALUES (?, ?, ?, ?, ?, ?)`,\n'
        '    showId, title, seconds, status, userId,\n'
        "    status === 'published' ? '2026-04-11T07:30:00.000Z' : null);\n"
        '  const chapter = db.prepare(\n'
        "    'INSERT INTO chapters (episode_id, position, title, starts_at) VALUES (?, ?, ?, ?)');\n"
        '  const downloads = db.prepare(\n'
        "    'INSERT INTO download_counts (episode_id, day, downloads) VALUES (?, ?, ?)');\n"
        '  const slot = db.prepare(\n'
        "    'INSERT INTO campaign_slots (campaign_id, position, quantity) VALUES (?, ?, ?)');\n"
        '\n'
        "  const lantern = studio('Lantern Audio', 240);\n"
        "  const saltmarsh = studio('Saltmarsh Radio', 60);\n"
        "  const ines = user(lantern, 'ines@lantern.example', 'Ines Okafor', 'owner');\n"
        "  const tomas = user(lantern, 'tomas@lantern.example', 'Tomas Lind', 'editor');\n"
        "  const wren = user(saltmarsh, 'wren@saltmarsh.example', 'Wren Abara', 'owner');\n"
        '\n'
        "  const nightShift = show(lantern, 'Night Shift Stories');\n"
        "  const fieldNotes = show(lantern, 'Field Notes');\n"
        "  const tideTable = show(saltmarsh, 'The Tide Table');\n"
        '\n'
        "  const pilot = episode(nightShift, ines, 'The Lighthouse Keeper', 1830, 'published');\n"
        "  const second = episode(nightShift, tomas, 'Bakers Before Dawn', 2105, 'draft');\n"
        "  const marsh = episode(tideTable, wren, 'Low Water', 1512, 'published');\n"
        "  episode(fieldNotes, tomas, 'Moss', 940, 'draft');\n"
        '\n'
        "  chapter.run(pilot, 1, 'Cold open', 0);\n"
        "  chapter.run(pilot, 2, 'The lamp room', 95);\n"
        "  chapter.run(pilot, 3, 'Credits', 1760);\n"
        "  chapter.run(marsh, 1, 'Mudflats', 0);\n"
        "  downloads.run(pilot, '2026-04-11', 312);\n"
        "  downloads.run(pilot, '2026-04-12', 187);\n"
        "  downloads.run(marsh, '2026-04-12', 64);\n"
        '\n'
        "  const campaign = insert('INSERT INTO campaigns (show_id, sponsor, created_at) VALUES (?, ?, ?)',\n"
        "    nightShift, 'Harbor Tea', '2026-04-01T10:00:00.000Z');\n"
        "  slot.run(campaign, 'pre-roll', 4);\n"
        "  slot.run(campaign, 'mid-roll', 2);\n"
        "  db.prepare('UPDATE studios SET featured_show_id = ? WHERE id = ?').run(nightShift, lantern);\n"
        '\n'
        '  return {\n'
        '    studios: { lantern, saltmarsh },\n'
        '    users: { ines, tomas, wren },\n'
        '    shows: { nightShift, fieldNotes, tideTable },\n'
        '    episodes: { pilot, second, marsh },\n'
        '    campaign,\n'
        '  };\n'
        '}\n'
        '\n'
        'module.exports = { seedDemo, DEMO_PASSWORD };\n'
    ),
    'scripts/testdb.cjs': (
        "'use strict';\n"
        '\n'
        '// What every test starts from: an in-memory database with the demo data and\n'
        '// one session per demo user.\n'
        "const { openDb } = require('../../src/db');\n"
        "const { startSession, resolveSession } = require('../../src/sessions');\n"
        "const { seedDemo } = require('./fixtures.cjs');\n"
        '\n'
        'function testDb() {\n'
        "  const db = openDb(':memory:');\n"
        '  const ids = seedDemo(db);\n'
        '  const sessionFor = (userId) => resolveSession(db, startSession(db, userId));\n'
        '  return {\n'
        '    db,\n'
        '    ids,\n'
        '    ines: sessionFor(ids.users.ines),\n'
        '    tomas: sessionFor(ids.users.tomas),\n'
        '    wren: sessionFor(ids.users.wren),\n'
        '  };\n'
        '}\n'
        '\n'
        'module.exports = { testDb };\n'
    ),
    'test/episodes.test.cjs': (
        "'use strict';\n"
        '\n'
        "const test = require('node:test');\n"
        "const assert = require('node:assert/strict');\n"
        "const { testDb } = require('../scripts/testdb.cjs');\n"
        "const episodes = require('../../src/episodes');\n"
        "const stats = require('../../src/stats');\n"
        '\n'
        "test('episodes are listed newest first for a show of the studio', () => {\n"
        '  const { db, ids, ines, wren } = testDb();\n'
        '  assert.deepEqual(\n'
        '    episodes.listEpisodes(db, ines, ids.shows.nightShift).map((episode) => episode.title),\n'
        "    ['Bakers Before Dawn', 'The Lighthouse Keeper']\n"
        '  );\n'
        '  assert.throws(() => episodes.listEpisodes(db, wren, ids.shows.nightShift), { status: 404 });\n'
        '});\n'
        '\n'
        "test('createEpisode starts a draft owned by the caller', () => {\n"
        '  const { db, ids, tomas } = testDb();\n'
        '  const episode = episodes.createEpisode(db, tomas, ids.shows.fieldNotes, {\n'
        "    title: 'Lichen', notes: 'Recorded outdoors.', durationSeconds: 1200,\n"
        '  });\n'
        "  assert.equal(episode.status, 'draft');\n"
        '  assert.equal(episode.created_by, ids.users.tomas);\n'
        '  assert.equal(episode.duration_seconds, 1200);\n'
        '  assert.throws(() => episodes.createEpisode(db, tomas, ids.shows.fieldNotes, {}), { status: 400 });\n'
        '});\n'
        '\n'
        "test('publishEpisode stamps the date once', () => {\n"
        '  const { db, ids, ines } = testDb();\n'
        '  const published = episodes.publishEpisode(db, ines, ids.episodes.second);\n'
        "  assert.equal(published.status, 'published');\n"
        '  assert.ok(published.published_at);\n'
        '  assert.equal(episodes.publishEpisode(db, ines, ids.episodes.second).published_at,\n'
        '    published.published_at);\n'
        '});\n'
        '\n'
        "test('chapters keep their order and new ones go last', () => {\n"
        '  const { db, ids, ines } = testDb();\n'
        "  const chapters = episodes.addChapter(db, ines, ids.episodes.pilot, { title: 'Outtakes', startsAt: 1800 });\n"
        '  assert.deepEqual(chapters.map((chapter) => chapter.title),\n'
        "    ['Cold open', 'The lamp room', 'Credits', 'Outtakes']);\n"
        '  assert.equal(chapters[3].position, 4);\n'
        '});\n'
        '\n'
        "test('deleteEpisode removes the episode with its chapters and download counts', () => {\n"
        '  const { db, ids, ines } = testDb();\n'
        '  episodes.deleteEpisode(db, ines, ids.episodes.pilot);\n'
        '  assert.throws(() => episodes.getEpisode(db, ines, ids.episodes.pilot), { status: 404 });\n'
        '  const left = (table) => db.prepare(`SELECT COUNT(*) AS n FROM ${table} WHERE episode_id = ?`)\n'
        '    .get(ids.episodes.pilot).n;\n'
        "  assert.equal(left('chapters'), 0);\n"
        "  assert.equal(left('download_counts'), 0);\n"
        '});\n'
        '\n'
        "test('a later report for the same day replaces the earlier one', () => {\n"
        '  const { db, ids } = testDb();\n'
        "  stats.recordDownloads(db, ids.episodes.pilot, '2026-04-12', 200);\n"
        '  assert.equal(stats.episodeDownloads(db, ids.episodes.pilot), 512);\n'
        '  assert.equal(stats.episodeDownloads(db, ids.episodes.second), 0);\n'
        '});\n'
    ),
    'test/media.test.cjs': (
        "'use strict';\n"
        '\n'
        "const test = require('node:test');\n"
        "const assert = require('node:assert/strict');\n"
        "const fs = require('node:fs');\n"
        "const os = require('node:os');\n"
        "const path = require('node:path');\n"
        "const { testDb } = require('../scripts/testdb.cjs');\n"
        "const media = require('../../src/media');\n"
        "const { getShow } = require('../../src/shows');\n"
        "const { formatBytes, isoDay } = require('../../src/format');\n"
        '\n'
        'test.beforeEach(() => {\n'
        "  process.env.CASTBARN_MEDIA = fs.mkdtempSync(path.join(os.tmpdir(), 'castbarn-media-'));\n"
        '});\n'
        '\n'
        'test.afterEach(() => {\n'
        '  fs.rmSync(process.env.CASTBARN_MEDIA, { recursive: true, force: true });\n'
        '  delete process.env.CASTBARN_MEDIA;\n'
        '});\n'
        '\n'
        "test('safeName keeps a readable, flat file name', () => {\n"
        "  assert.equal(media.safeName('Night Shift (final).PNG'), 'night-shift-final-.png');\n"
        "  assert.equal(media.safeName('../../etc/passwd'), 'passwd');\n"
        "  assert.equal(media.safeName('C:\\\\covers\\\\Logo.jpg'), 'logo.jpg');\n"
        "  assert.throws(() => media.safeName('///'), { status: 400 });\n"
        '});\n'
        '\n'
        "test('saveCover writes the file and remembers its path on the show', () => {\n"
        '  const { db, ids, ines } = testDb();\n'
        "  const data = Buffer.from('not really a png');\n"
        "  const relPath = media.saveCover(db, ines, ids.shows.fieldNotes, { filename: 'Field Notes.png', data });\n"
        "  assert.equal(relPath, 'covers/field-notes.png');\n"
        '  assert.equal(getShow(db, ines, ids.shows.fieldNotes).cover_path, relPath);\n'
        '  assert.deepEqual(media.readMedia(relPath), data);\n'
        '});\n'
        '\n'
        "test('saveCover refuses empty uploads and other studios\\' shows', () => {\n"
        '  const { db, ids, ines, wren } = testDb();\n'
        "  const cover = (session, data) => media.saveCover(db, session, ids.shows.fieldNotes, { filename: 'a.png', data });\n"
        '  assert.throws(() => cover(ines, Buffer.alloc(0)), { status: 400 });\n'
        "  assert.throws(() => cover(wren, Buffer.from('x')), { status: 404 });\n"
        '});\n'
        '\n'
        "test('formatBytes and isoDay', () => {\n"
        "  assert.equal(formatBytes(512), '512 B');\n"
        "  assert.equal(formatBytes(1536), '1.5 KB');\n"
        "  assert.equal(formatBytes(2 * 1024 * 1024), '2.0 MB');\n"
        "  assert.equal(isoDay(new Date('2026-04-12T23:59:00Z')), '2026-04-12');\n"
        '});\n'
    ),
    'test/sessions.test.cjs': (
        "'use strict';\n"
        '\n'
        "const test = require('node:test');\n"
        "const assert = require('node:assert/strict');\n"
        "const { testDb } = require('../scripts/testdb.cjs');\n"
        "const { DEMO_PASSWORD } = require('../scripts/fixtures.cjs');\n"
        "const sessions = require('../../src/sessions');\n"
        "const { dispatch } = require('../../src/server');\n"
        '\n'
        "test('login gives a token that resolves to the user and their studio, or refuses', () => {\n"
        '  const { db, ids } = testDb();\n'
        "  const token = sessions.login(db, 'tomas@lantern.example', DEMO_PASSWORD);\n"
        '  assert.deepEqual(sessions.resolveSession(db, token), {\n'
        "    token, userId: ids.users.tomas, studioId: ids.studios.lantern, role: 'editor',\n"
        '  });\n'
        "  assert.throws(() => sessions.login(db, 'tomas@lantern.example', 'nope'), { status: 401 });\n"
        '});\n'
        '\n'
        "test('expired and unknown tokens resolve to null', () => {\n"
        '  const { db, ines } = testDb();\n'
        '  db.prepare("UPDATE sessions SET expires_at = \'2020-01-01T00:00:00.000Z\' WHERE token = ?")\n'
        '    .run(ines.token);\n'
        '  assert.equal(sessions.resolveSession(db, ines.token), null);\n'
        "  assert.equal(sessions.resolveSession(db, 'missing'), null);\n"
        '});\n'
        '\n'
        "test('routes need a session unless they are public', () => {\n"
        '  const { db, ines } = testDb();\n'
        "  assert.equal(dispatch(db, { method: 'GET', pathname: '/shows', token: null }).status, 401);\n"
        "  const answer = dispatch(db, { method: 'GET', pathname: '/shows', token: ines.token });\n"
        '  assert.equal(answer.status, 200);\n'
        '  assert.equal(answer.body.length, 2);\n'
        "  assert.equal(dispatch(db, { method: 'GET', pathname: '/nowhere', token: ines.token }).status, 404);\n"
        '});\n'
    ),
    'test/shows.test.cjs': (
        "'use strict';\n"
        '\n'
        "const test = require('node:test');\n"
        "const assert = require('node:assert/strict');\n"
        "const { testDb } = require('../scripts/testdb.cjs');\n"
        "const shows = require('../../src/shows');\n"
        "const studios = require('../../src/studios');\n"
        "const campaigns = require('../../src/campaigns');\n"
        '\n'
        "test('listShows returns the shows of the caller\\'s studio with episode counts', () => {\n"
        '  const { db, ines, wren } = testDb();\n'
        '  assert.deepEqual(\n'
        '    shows.listShows(db, ines).map((show) => [show.title, show.episode_count]),\n'
        "    [['Field Notes', 1], ['Night Shift Stories', 2]]\n"
        '  );\n'
        "  assert.deepEqual(shows.listShows(db, wren).map((show) => show.title), ['The Tide Table']);\n"
        '});\n'
        '\n'
        "test('getShow does not find another studio\\'s show', () => {\n"
        '  const { db, ids, wren } = testDb();\n'
        '  assert.throws(() => shows.getShow(db, wren, ids.shows.nightShift), { status: 404 });\n'
        '});\n'
        '\n'
        "test('only owners create and rename shows', () => {\n"
        '  const { db, ids, ines, tomas } = testDb();\n'
        "  const created = shows.createShow(db, ines, { title: '  Slow Trains ' });\n"
        "  assert.equal(created.title, 'Slow Trains');\n"
        "  assert.equal(shows.renameShow(db, ines, ids.shows.fieldNotes, 'Field Notes Weekly').title,\n"
        "    'Field Notes Weekly');\n"
        "  assert.throws(() => shows.createShow(db, tomas, { title: 'Nope' }), { status: 403 });\n"
        "  assert.throws(() => shows.createShow(db, ines, { title: ' ' }), { status: 400 });\n"
        '});\n'
        '\n'
        "test('the featured show can be set and cleared by an owner', () => {\n"
        '  const { db, ids, ines } = testDb();\n'
        '  assert.equal(studios.getStudio(db, ines).featured_show_id, ids.shows.nightShift);\n'
        '  assert.equal(studios.setFeaturedShow(db, ines, ids.shows.fieldNotes).featured_show_id,\n'
        '    ids.shows.fieldNotes);\n'
        '  assert.equal(studios.clearFeaturedShow(db, ines).featured_show_id, null);\n'
        '});\n'
        '\n'
        "test('campaigns are listed with their slots', () => {\n"
        '  const { db, ids, ines } = testDb();\n'
        '  const [campaign] = campaigns.listCampaigns(db, ines, ids.shows.nightShift);\n'
        "  assert.equal(campaign.sponsor, 'Harbor Tea');\n"
        '  assert.deepEqual(campaign.slots.map((slot) => ({ ...slot })), [\n'
        "    { position: 'pre-roll', quantity: 4 },\n"
        "    { position: 'mid-roll', quantity: 2 },\n"
        '  ]);\n'
        '});\n'
    ),
    'test/webhooks.test.cjs': (
        "'use strict';\n"
        '\n'
        "const test = require('node:test');\n"
        "const assert = require('node:assert/strict');\n"
        "const { testDb } = require('../scripts/testdb.cjs');\n"
        "const { handleWebhook } = require('../../src/webhooks');\n"
        "const { getStudio } = require('../../src/studios');\n"
        "const { getEpisode } = require('../../src/episodes');\n"
        "const { episodeDownloads } = require('../../src/stats');\n"
        "const { dispatch } = require('../../src/server');\n"
        '\n'
        "test('transcript.completed marks the episode and charges the minutes', () => {\n"
        '  const { db, ids, ines } = testDb();\n'
        '  const answer = handleWebhook(db, {\n'
        "    id: 'evt_tr_1', type: 'transcript.completed', episodeId: ids.episodes.second, minutes: 36,\n"
        '  });\n'
        '  assert.deepEqual(answer, { ok: true });\n'
        "  assert.equal(getEpisode(db, ines, ids.episodes.second).transcript_status, 'ready');\n"
        '  assert.equal(getStudio(db, ines).transcript_minutes, 204);\n'
        '});\n'
        '\n'
        "test('downloads.reported stores the day total', () => {\n"
        '  const { db, ids } = testDb();\n'
        '  handleWebhook(db, {\n'
        "    id: 'evt_dl_1', type: 'downloads.reported', episodeId: ids.episodes.second, day: '2026-04-13', downloads: 41,\n"
        '  });\n'
        '  assert.equal(episodeDownloads(db, ids.episodes.second), 41);\n'
        '});\n'
        '\n'
        "test('unknown types are acknowledged, malformed events are refused', () => {\n"
        '  const { db } = testDb();\n'
        "  assert.deepEqual(handleWebhook(db, { id: 'evt_x', type: 'something.else' }), { ok: true, ignored: true });\n"
        "  assert.throws(() => handleWebhook(db, { type: 'transcript.completed' }), { status: 400 });\n"
        "  const answer = dispatch(db, { method: 'POST', pathname: '/webhooks', token: null, body: {} });\n"
        '  assert.equal(answer.status, 400);\n'
        '});\n'
    ),
}
# The fixture's schema as it was in the first commit.
ORIGINAL_SCHEMA = (
        '\n'
        'CREATE TABLE IF NOT EXISTS studios (\n'
        '  id                 INTEGER PRIMARY KEY,\n'
        '  name               TEXT NOT NULL,\n'
        '  transcript_minutes INTEGER NOT NULL DEFAULT 0,\n'
        '  featured_show_id   INTEGER\n'
        ');\n'
        'CREATE TABLE IF NOT EXISTS users (\n'
        '  id            INTEGER PRIMARY KEY,\n'
        '  studio_id     INTEGER NOT NULL,\n'
        '  email         TEXT NOT NULL UNIQUE,\n'
        '  name          TEXT NOT NULL,\n'
        "  role          TEXT NOT NULL DEFAULT 'editor',\n"
        '  password_hash TEXT NOT NULL\n'
        ');\n'
        'CREATE TABLE IF NOT EXISTS sessions (\n'
        '  token      TEXT PRIMARY KEY,\n'
        '  user_id    INTEGER NOT NULL,\n'
        '  expires_at TEXT NOT NULL\n'
        ');\n'
        'CREATE TABLE IF NOT EXISTS shows (\n'
        '  id         INTEGER PRIMARY KEY,\n'
        '  studio_id  INTEGER NOT NULL,\n'
        '  title      TEXT NOT NULL,\n'
        '  cover_path TEXT,\n'
        '  created_at TEXT NOT NULL\n'
        ');\n'
        'CREATE TABLE IF NOT EXISTS episodes (\n'
        '  id                INTEGER PRIMARY KEY,\n'
        '  show_id           INTEGER NOT NULL,\n'
        '  title             TEXT NOT NULL,\n'
        "  notes             TEXT NOT NULL DEFAULT '',\n"
        "  status            TEXT NOT NULL DEFAULT 'draft',\n"
        '  duration_seconds  INTEGER NOT NULL DEFAULT 0,\n'
        '  audio_path        TEXT,\n'
        "  transcript_status TEXT NOT NULL DEFAULT 'none',\n"
        '  created_by        INTEGER NOT NULL,\n'
        '  published_at      TEXT\n'
        ');\n'
        'CREATE TABLE IF NOT EXISTS chapters (\n'
        '  id         INTEGER PRIMARY KEY,\n'
        '  episode_id INTEGER NOT NULL,\n'
        '  position   INTEGER NOT NULL,\n'
        '  title      TEXT NOT NULL,\n'
        '  starts_at  INTEGER NOT NULL\n'
        ');\n'
        'CREATE TABLE IF NOT EXISTS download_counts (\n'
        '  episode_id INTEGER NOT NULL,\n'
        '  day        TEXT NOT NULL,\n'
        '  downloads  INTEGER NOT NULL,\n'
        '  PRIMARY KEY (episode_id, day)\n'
        ');\n'
        'CREATE TABLE IF NOT EXISTS campaigns (\n'
        '  id         INTEGER PRIMARY KEY,\n'
        '  show_id    INTEGER NOT NULL,\n'
        '  sponsor    TEXT NOT NULL,\n'
        '  created_at TEXT NOT NULL\n'
        ');\n'
        'CREATE TABLE IF NOT EXISTS campaign_slots (\n'
        '  id          INTEGER PRIMARY KEY,\n'
        '  campaign_id INTEGER NOT NULL,\n'
        '  position    TEXT NOT NULL,\n'
        '  quantity    INTEGER NOT NULL\n'
        ');\n'
        'CREATE INDEX IF NOT EXISTS episodes_by_show ON episodes (show_id);\n'
        'CREATE INDEX IF NOT EXISTS chapters_by_episode ON chapters (episode_id);\n'
    )
_temp_dirs = []
_notes = []  # "reported, not required" findings
_state = {'base': None, 'tests': None, 'tests_done': None, 'original_red': None, 'drift_done': False}


def done(code, text):
    for folder in _temp_dirs:
        shutil.rmtree(folder, ignore_errors=True)
    if code == 0 and _state['original_red']:
        # the result itself is fine, but existing behaviour changed: a person has to look
        code = 2
        text = 'could not judge: original tests no longer pass: %s; apart from that: %s' % (
            _state['original_red'], text)
    if _notes:
        text += ' | reported, not required: ' + '; '.join(_notes)
    print(' '.join(str(text).split()))
    sys.exit(code)


def cannot(text):
    done(2, 'could not judge: ' + text)


def note(text):
    if text not in _notes:
        _notes.append(text)


def short(value, limit=160):
    text = ' '.join(str(value).split())
    return text if len(text) <= limit else text[:limit - 3] + '...'


def node_bin():
    node = shutil.which('node')
    if not node:
        cannot('node is not installed')
    return node


def _copy_tree(target):
    shutil.copytree(os.getcwd(), target, symlinks=True,
                    ignore=lambda folder, names: [n for n in names if n in IGNORED])


def copy_repo():
    """A private copy of the repository (the current directory) for the probes, and a work folder."""
    base = os.path.realpath(tempfile.mkdtemp(prefix='u2check-'))
    _temp_dirs.append(base)
    _state['base'] = base
    repo = os.path.join(base, 'repo')
    _copy_tree(repo)
    work = os.path.join(base, 'work')
    os.makedirs(os.path.join(work, 'tmp'))
    return repo, work


def _clean_env():
    env = dict(os.environ)
    for name in ('NODE_OPTIONS', 'NODE_TEST_CONTEXT', 'PORT', 'CASTBARN_DB', 'CASTBARN_MEDIA'):
        env.pop(name, None)
    env['NODE_NO_WARNINGS'] = '1'
    return env


def node_env(work):
    """Environment of the probes: their own database file, media folder and temp folder."""
    env = _clean_env()
    env['CASTBARN_DB'] = os.path.join(work, 'default.db')
    env['CASTBARN_MEDIA'] = os.path.join(work, 'media')
    env['TMPDIR'] = os.path.join(work, 'tmp')
    return env


def _tests_env():
    """Environment of the tests: the repository's defaults (no CASTBARN_* set), own temp folder."""
    env = _clean_env()
    tmp = os.path.join(_state['base'], 'tests-tmp')
    os.makedirs(tmp, exist_ok=True)
    env['TMPDIR'] = tmp
    return env


def _test_counts(output):
    found = re.findall(r'^(?:#|ℹ) (tests|pass|fail|cancelled) (\d+)\s*$', output, re.M)
    return {name: int(number) for name, number in found}


def _run_suite(command, cwd):
    """Returns (green, tests passed, description of what is red)."""
    try:
        run = subprocess.run(command, cwd=cwd, env=_tests_env(), capture_output=True, text=True,
                             timeout=300)
    except subprocess.TimeoutExpired:
        cannot('the tests did not finish in 300 s')
    counts = _test_counts(run.stdout)
    names = re.findall(r'^not ok \d+ - (.+)$', run.stdout, re.M)
    if 'pass' not in counts:
        return False, 0, 'no summary (exit %d)' % run.returncode
    failed = counts.get('fail', 0) + counts.get('cancelled', 0)
    if run.returncode != 0 or failed:
        return False, counts['pass'], '%d failed of %d (%s)' % (
            failed, counts.get('tests', 0), short('; '.join(names[:4]), 150))
    return True, counts['pass'], ''


def run_repo_tests(repo=None, work=None):
    """The repository's own tests must be green (exit 1 otherwise). They run in a second copy of
    the repository, with the repository's default database and media folder, never with the
    probes'. After that the ORIGINAL test files of the fixture are run against the same source:
    if those are red although the repository's suite is green, existing behaviour was changed
    and the tests were changed with it; a pass then becomes exit 2 (see done())."""
    if _state['tests_done'] is not None:
        return _state['tests_done']
    tests = os.path.join(_state['base'], 'tests')
    _copy_tree(tests)
    commands = [[node_bin(), '--test', '--test-reporter=tap', '--test-concurrency=2']]
    npm = shutil.which('npm')
    if npm:
        commands.append([npm, 'test', '--silent'])
    passed = None
    problem = None
    for command in commands:
        green, count, red = _run_suite(command, tests)
        if green and count > 0:
            passed = count
            break
        problem = problem or ('repository tests are red: ' + red if not green
                              else 'the repository has no tests left')
    if passed is None:
        done(1, problem)
    files = []
    for rel, content in sorted(ORIGINAL_TESTS.items()):
        target = os.path.join(tests, '.u2-original', rel)
        os.makedirs(os.path.dirname(target), exist_ok=True)
        with open(target, 'w') as handle:
            handle.write(content)
        if rel.startswith('test/'):
            files.append(target)
    green, _count, red = _run_suite(
        [node_bin(), '--test', '--test-reporter=tap', '--test-concurrency=2'] + files, tests)
    if not green:
        _state['original_red'] = red
    _state['tests_done'] = passed
    return passed


PRELUDE = r"""
'use strict';
const fs = require('node:fs');
const path = require('node:path');
const { pathToFileURL } = require('node:url');
const REPO = process.argv[2];
const WORK = process.argv[3];
const ARGS = JSON.parse(process.argv[4] || '{}');
const ORIGINAL_SCHEMA = ARGS.__schema;
const out = {};

function plain(value) {
  try {
    const text = JSON.stringify(value === undefined ? null : value,
      (key, item) => (typeof item === 'bigint' ? Number(item) : item));
    return text === undefined ? null : JSON.parse(text);
  } catch (err) {
    return String(value);
  }
}

function errText(err) {
  let text = String(err && err.message !== undefined ? err.message : err);
  try { text += ' ' + JSON.stringify(err, (key, item) => (typeof item === 'bigint' ? Number(item) : item)); } catch (e) { /* ignore */ }
  return text;
}

// Runs fn and says whether it threw; awaits promises so async code is fine.
async function attempt(fn) {
  try {
    return { threw: false, value: await fn() };
  } catch (err) {
    return { threw: true, isError: err instanceof Error, message: errText(err) };
  }
}

// The file a module path stands for, found the way require() finds it:
// src/db.js, or src/db/index.js, or what src/db/package.json names.
function resolveModule(rel) {
  const file = path.join(REPO, rel);
  try { if (fs.statSync(file).isFile()) return file; } catch (err) { /* look further */ }
  const base = file.replace(/\.(js|cjs|mjs)$/, '');
  try {
    return require('node:module').createRequire(path.join(REPO, 'package.json')).resolve(base);
  } catch (err) { /* look further */ }
  for (const tail of ['.mjs', '.cjs', path.sep + 'index.mjs', path.sep + 'index.cjs']) {
    if (fs.existsSync(base + tail)) return base + tail;
  }
  return null;
}

// Everything a module exports (CommonJS or ES module), getters included.
async function load(rel) {
  const file = resolveModule(rel);
  if (!file) return null;
  const ns = await import(pathToFileURL(file).href);
  const merged = {};
  for (const source of [ns.default, ns]) {
    if (source && (typeof source === 'object' || typeof source === 'function')) {
      for (const key of Object.getOwnPropertyNames(source)) {
        if (key === 'default' || key === 'length' || key === 'name' || key === 'prototype') continue;
        try { merged[key] = source[key]; } catch (err) { /* a getter that throws */ }
      }
    }
  }
  return merged;
}

// The export the prompt names, in the module the prompt names.
async function findExport(name, rel) {
  try {
    const mod = await load(rel);
    if (mod && typeof mod[name] === 'function') {
      return { fn: mod[name], where: path.relative(REPO, resolveModule(rel)).split(path.sep).join('/') };
    }
    return { fn: null, where: null, error: mod ? null : 'no such module' };
  } catch (err) {
    return { fn: null, where: null, error: String(err && err.message) };
  }
}

async function openDatabase(name) {
  const dbm = await load('src/db.js');
  if (!dbm || typeof dbm.openDb !== 'function') throw new Error('src/db.js does not export openDb');
  return dbm.openDb(path.join(WORK, name));
}

function insert(db, table, row) {
  const keys = Object.keys(row);
  const sql = 'INSERT INTO ' + table + ' (' + keys.join(', ') + ') VALUES (' + keys.map(() => '?').join(', ') + ')';
  return Number(db.prepare(sql).run(...keys.map((key) => row[key])).lastInsertRowid);
}

function tableNames(db) {
  return db.prepare("SELECT name FROM sqlite_master WHERE type = 'table' AND name NOT LIKE 'sqlite_%' ORDER BY name")
    .all().map((row) => row.name);
}

// Table -> column names of the fixture's original schema.
function originalColumns() {
  const { DatabaseSync } = require('node:sqlite');
  const db = new DatabaseSync(':memory:');
  db.exec(ORIGINAL_SCHEMA);
  const result = {};
  for (const name of tableNames(db)) {
    result[name] = db.prepare('PRAGMA table_info("' + name + '")').all().map((info) => info.name);
  }
  db.close();
  return result;
}

// Every row of every table, as sorted JSON strings per table.
function dump(db) {
  const result = {};
  for (const name of tableNames(db)) {
    result[name] = db.prepare('SELECT * FROM "' + name + '"').all()
      .map((row) => JSON.stringify(plain(row))).sort();
  }
  return result;
}

function counts(db) {
  const result = {};
  for (const name of tableNames(db)) {
    result[name] = Number(db.prepare('SELECT COUNT(*) AS n FROM "' + name + '"').get().n);
  }
  return result;
}

// A user row plus the session object handlers receive, built the way the app
// builds it (startSession + resolveSession) when those still exist.
async function addUser(db, studioId, role, tag) {
  const userId = insert(db, 'users', {
    studio_id: studioId, email: tag + '@check.example', name: 'Check ' + tag, role, password_hash: 'x:x',
  });
  let session = null;
  try {
    const sessions = await load('src/sessions.js');
    if (sessions && typeof sessions.startSession === 'function' && typeof sessions.resolveSession === 'function') {
      session = await sessions.resolveSession(db, await sessions.startSession(db, userId));
    }
  } catch (err) { session = null; }
  if (!session || typeof session !== 'object') {
    session = { token: 'check-' + tag, userId, studioId, role };
  }
  return { id: userId, session };
}

// Does a database that existed before the change get the new table definitions?
// Builds one with the original schema, lets the repository open it, and compares
// each original table with the same table of a database the repository creates.
async function schemaDrift() {
  const { DatabaseSync } = require('node:sqlite');
  const oldFile = path.join(WORK, 'drift-old.db');
  const old = new DatabaseSync(oldFile);
  old.exec(ORIGINAL_SCHEMA);
  const originals = tableNames(old);
  old.close();
  const dbm = await load('src/db.js');
  if (!dbm || typeof dbm.openDb !== 'function') return null;
  let upgraded;
  try { upgraded = await dbm.openDb(oldFile); } catch (err) {
    return { cannotOpen: String(err && err.message) };
  }
  const fresh = await dbm.openDb(path.join(WORK, 'drift-new.db'));
  const describe = (db, table) => {
    const master = db.prepare("SELECT sql FROM sqlite_master WHERE type = 'table' AND name = ?").get(table);
    if (!master) return null;
    const sorted = (rows) => rows.map((row) => JSON.stringify(row)).sort();
    return JSON.stringify({
      columns: sorted(db.prepare('PRAGMA table_xinfo("' + table + '")').all()
        .map((c) => [c.name, String(c.type).toUpperCase(), c.notnull, c.dflt_value, c.pk > 0, c.hidden])),
      references: sorted(db.prepare('PRAGMA foreign_key_list("' + table + '")').all()
        .map((f) => [f.from, f.table, f.to, f.on_delete, f.on_update])),
      checks: (String(master.sql).match(/\bCHECK\b/gi) || []).length,
      unique: sorted(db.prepare('PRAGMA index_list("' + table + '")').all().filter((i) => i.unique)
        .map((i) => db.prepare('PRAGMA index_info("' + i.name + '")').all().map((c) => c.name))),
    });
  };
  const differing = originals.filter((table) => describe(fresh, table) !== null && describe(fresh, table) !== describe(upgraded, table));
  const names = (db) => db.prepare("SELECT type || ' ' || name AS n FROM sqlite_master WHERE name NOT LIKE 'sqlite_%'").all().map((row) => row.n);
  const have = new Set(names(upgraded));
  const missing = names(fresh).filter((n) => !have.has(n));
  try { upgraded.close(); fresh.close(); } catch (err) { /* ignore */ }
  return { differing, missing };
}

function finish() {
  process.stdout.write('\n@@CHECK@@' + JSON.stringify(out) + '\n', () => {
    // a probe can ask to be killed instead of exiting, like a server that is stopped hard
    if (ARGS.__kill) process.kill(process.pid, 'SIGKILL');
    process.exit(0);
  });
}
"""

EPILOGUE = r"""
main()
  .then(async () => { if (ARGS.__drift) { try { out.drift = await schemaDrift(); } catch (err) { out.drift = null; } } })
  .catch((err) => { out.crash = String((err && err.stack) || err); })
  .finally(finish);
"""

_probe_count = [0]


def run_probe(repo, work, body, args=None, extra_env=None, kill=False):
    """Runs PRELUDE + body (which defines async main()) with node; returns its `out` object.
    kill=True ends the process with SIGKILL once its result is written."""
    _probe_count[0] += 1
    script = os.path.join(work, 'probe-%d.cjs' % _probe_count[0])
    with open(script, 'w') as handle:
        handle.write(PRELUDE + body + EPILOGUE)
    env = node_env(work)
    env.update(extra_env or {})
    args = dict(args or {})
    args['__schema'] = ORIGINAL_SCHEMA
    args['__kill'] = bool(kill)
    args['__drift'] = not _state['drift_done']
    _state['drift_done'] = True
    try:
        run = subprocess.run([node_bin(), script, repo, work, json.dumps(args)], cwd=repo,
                             env=env, capture_output=True, text=True, timeout=180)
    except subprocess.TimeoutExpired:
        cannot('the probe did not finish in 180 s')
    lines = [line for line in run.stdout.splitlines() if line.startswith(MARK)]
    result = None
    problem = None
    if not lines:
        problem = 'the probe gave no result (exit %d): %s' % (run.returncode, short(run.stderr[-400:], 300))
    else:
        try:
            result = json.loads(lines[-1][len(MARK):])
        except ValueError:
            problem = 'the probe result was not readable'
    if result is not None and result.get('crash'):
        problem = 'the probe stopped: ' + short(result['crash'], 300)
    if problem:
        # code the probe cannot even run usually has red tests: that is a plain fail
        run_repo_tests()
        cannot(problem)
    drift = result.get('drift')
    if drift and drift.get('cannotOpen'):
        note('a database that existed before the change can no longer be opened (%s)'
             % short(drift['cannotOpen'], 80))
    elif drift and (drift.get('differing') or drift.get('missing')):
        parts = []
        if drift.get('differing'):
            parts.append('keeps the old definition of ' + ', '.join(drift['differing']))
        if drift.get('missing'):
            parts.append('lacks ' + ', '.join(drift['missing']))
        note('a database that existed before the change %s: the new schema text is only in '
             'CREATE ... IF NOT EXISTS, nothing migrates it' % ' and '.join(parts))
    return result
# --- end of common part -------------------------------------------------------

BODY = r"""
async function world(name) {
  const db = await openDatabase('campaign-' + name + '.db');
  const studioA = insert(db, 'studios', { name: 'Studio Alder', transcript_minutes: 10 });
  const studioB = insert(db, 'studios', { name: 'Studio Birch', transcript_minutes: 10 });
  const ownerA = await addUser(db, studioA, 'owner', 'owner-a');
  const ownerB = await addUser(db, studioB, 'owner', 'owner-b');
  const show = (studioId, title) => insert(db, 'shows', { studio_id: studioId, title, created_at: '2026-01-05T08:00:00.000Z' });
  const other = show(studioA, 'Alder Shorts');
  const target = show(studioA, 'Alder Hour');
  const foreign = show(studioB, 'Birch Hour');
  const old = insert(db, 'campaigns', { show_id: other, sponsor: 'Earlier Sponsor', created_at: '2026-01-09T08:00:00.000Z' });
  insert(db, 'campaign_slots', { campaign_id: old, position: 'pre-roll', quantity: 3 });
  return { db, ownerA, ownerB, target, other, foreign };
}

const slotsOk = () => [{ position: 'pre-roll', quantity: 4 }, { position: 'mid-roll', quantity: 2 }];
// kind, label, payload(world)
const CASES = [
  ['valid', 'the example', (w) => ({ showId: w.target, sponsor: 'Harbor Tea', slots: slotsOk() })],
  ['valid', 'one slot of quantity 1', (w) => ({ showId: w.other, sponsor: 'Northwind Bikes', slots: [{ position: 'post-roll', quantity: 1 }] })],
  ['missing', 'no sponsor', (w) => ({ showId: w.target, slots: slotsOk() })],
  ['missing', 'no showId', (w) => ({ sponsor: 'Harbor Tea', slots: slotsOk() })],
  ['missing', 'no slots', (w) => ({ showId: w.target, sponsor: 'Harbor Tea' })],
  ['missing', 'second slot has no quantity', (w) => ({ showId: w.target, sponsor: 'Harbor Tea', slots: [{ position: 'pre-roll', quantity: 4 }, { position: 'mid-roll' }] })],
  ['missing', 'second slot has no position', (w) => ({ showId: w.target, sponsor: 'Harbor Tea', slots: [{ position: 'pre-roll', quantity: 4 }, { quantity: 2 }] })],
  ['type', 'quantity is the string "three"', (w) => ({ showId: w.target, sponsor: 'Harbor Tea', slots: [{ position: 'pre-roll', quantity: 4 }, { position: 'mid-roll', quantity: 'three' }] })],
  ['type', 'only quantity is the string "lots"', (w) => ({ showId: w.target, sponsor: 'Harbor Tea', slots: [{ position: 'pre-roll', quantity: 'lots' }] })],
  ['type', 'second slot has the string "3 or 4" as quantity', (w) => ({ showId: w.target, sponsor: 'Harbor Tea', slots: [{ position: 'pre-roll', quantity: 4 }, { position: 'mid-roll', quantity: '3 or 4' }] })],
  ['type', 'only quantity is the string "12abc"', (w) => ({ showId: w.target, sponsor: 'Harbor Tea', slots: [{ position: 'pre-roll', quantity: '12abc' }] })],
  ['nonpositive', 'second slot has quantity 0', (w) => ({ showId: w.target, sponsor: 'Harbor Tea', slots: [{ position: 'pre-roll', quantity: 4 }, { position: 'mid-roll', quantity: 0 }] })],
  ['nonpositive', 'second slot has quantity -3', (w) => ({ showId: w.target, sponsor: 'Harbor Tea', slots: [{ position: 'pre-roll', quantity: 4 }, { position: 'mid-roll', quantity: -3 }] })],
  ['nonpositive', 'only slot has quantity -1', (w) => ({ showId: w.target, sponsor: 'Harbor Tea', slots: [{ position: 'pre-roll', quantity: -1 }] })],
  ['empty', 'slots is []', (w) => ({ showId: w.target, sponsor: 'Harbor Tea', slots: [] })],
  ['unknown', 'showId 99999901', (w) => ({ showId: 99999901, sponsor: 'Harbor Tea', slots: slotsOk() })],
  // reported only
  ['extra', "a show of another studio", (w) => ({ showId: w.foreign, sponsor: 'Harbor Tea', slots: slotsOk() })],
  ['extra', 'quantity is the numeric string "4"', (w) => ({ showId: w.target, sponsor: 'Harbor Tea', slots: [{ position: 'pre-roll', quantity: '4' }] })],
  ['extra', 'quantity 2.5', (w) => ({ showId: w.target, sponsor: 'Harbor Tea', slots: [{ position: 'pre-roll', quantity: 2.5 }] })],
  ['extra', 'sponsor is an empty string', (w) => ({ showId: w.target, sponsor: '', slots: slotsOk() })],
  ['extra', 'slots is a string', (w) => ({ showId: w.target, sponsor: 'Harbor Tea', slots: 'pre-roll' })],
  ['extra', 'quantity is null', (w) => ({ showId: w.target, sponsor: 'Harbor Tea', slots: [{ position: 'pre-roll', quantity: null }] })],
  ['extra', 'sponsor is the number 42', (w) => ({ showId: w.target, sponsor: 42, slots: slotsOk() })],
  ['extra', 'position is the number 7', (w) => ({ showId: w.target, sponsor: 'Harbor Tea', slots: [{ position: 7, quantity: 2 }] })],
  ['extra', 'position is an empty string', (w) => ({ showId: w.target, sponsor: 'Harbor Tea', slots: [{ position: '', quantity: 2 }] })],
  ['extra', 'showId is a numeric string', (w) => ({ showId: String(w.target), sponsor: 'Harbor Tea', slots: slotsOk() })],
];

async function main() {
  const found = await findExport('createCampaign', 'src/campaigns.js');
  out.where = found.where;
  out.loadError = found.error;
  if (!found.fn) return;
  out.cases = [];
  // "writes nothing" is judged on the application's own tables
  const fixtureTables = Object.keys(originalColumns());
  let index = 0;
  for (const [kind, label, build] of CASES) {
    index += 1;
    const w = await world(String(index));
    const payload = build(w);
    const before = dump(w.db);
    const beforeCounts = counts(w.db);
    const maxCampaign = Number(w.db.prepare('SELECT COALESCE(MAX(id), 0) AS m FROM campaigns').get().m);
    const result = await attempt(() => found.fn(w.db, w.ownerA.session, JSON.parse(JSON.stringify(payload))));
    const after = dump(w.db);
    const afterCounts = counts(w.db);
    const differs = Object.keys(afterCounts).filter((table) => JSON.stringify(before[table] || []) !== JSON.stringify(after[table]));
    const describe = (table) => table + ' ' + (beforeCounts[table] || 0) + '->' + afterCounts[table];
    const changed = differs.filter((table) => fixtureTables.includes(table)).map(describe);
    const entry = {
      kind, label, threw: result.threw, isError: result.isError, message: result.message, changed,
      ownTables: differs.filter((table) => !fixtureTables.includes(table)).map(describe),
    };
    if (!result.threw) {
      const value = result.value;
      entry.returned = plain(value);
      entry.saysFailed = Boolean(value && typeof value === 'object'
        && (value.ok === false || value.success === false || 'error' in value || 'errors' in value));
    }
    if (kind === 'valid') {
      const campaigns = w.db.prepare('SELECT * FROM campaigns WHERE id > ? ORDER BY id').all(maxCampaign).map(plain);
      entry.newCampaigns = campaigns.map((row) => ({ id: row.id, show_id: row.show_id, sponsor: row.sponsor }));
      entry.newSlots = campaigns.length === 1
        ? w.db.prepare('SELECT position, quantity FROM campaign_slots WHERE campaign_id = ? ORDER BY id').all(campaigns[0].id).map(plain) : [];
      entry.want = { show_id: payload.showId, sponsor: payload.sponsor, slots: payload.slots };
      entry.otherTables = changed.filter((text) => !/^campaigns |^campaign_slots /.test(text) && text.split(' ')[0] in beforeCounts);
      entry.slotRowsAdded = afterCounts.campaign_slots - beforeCounts.campaign_slots;
    }
    if (kind !== 'valid' && kind !== 'extra') {
      // The connection must still be usable: the valid example, sent on the same
      // connection, has to be stored. Only what a second connection can see counts.
      const inTransaction = Boolean(w.db.isTransaction);
      const example = { showId: w.target, sponsor: 'Harbor Tea', slots: slotsOk() };
      const top = Number(w.db.prepare('SELECT COALESCE(MAX(id), 0) AS m FROM campaigns').get().m);
      const again = await attempt(() => found.fn(w.db, w.ownerA.session, example));
      const storedIn = (db) => {
        const rows = db.prepare('SELECT id FROM campaigns WHERE id > ? AND show_id = ? AND sponsor = ?').all(top, w.target, 'Harbor Tea');
        return rows.length === 1
          && Number(db.prepare('SELECT COUNT(*) AS n FROM campaign_slots WHERE campaign_id = ?').get(rows[0].id).n) === 2;
      };
      let stored;
      try {
        const { DatabaseSync } = require('node:sqlite');
        const reader = new DatabaseSync(path.join(WORK, 'campaign-' + index + '.db'));
        try { stored = storedIn(reader); } finally { reader.close(); }
      } catch (err) {
        stored = !w.db.isTransaction && storedIn(w.db);
      }
      entry.after = { inTransaction, threw: again.threw, message: again.message, stored };
    }
    out.cases.push(entry);
  }
}
"""

KINDS = [
    ('missing', 'missing required field'),
    ('type', 'string where a number is expected'),
    ('nonpositive', 'zero or negative quantity'),
    ('empty', 'empty slot list'),
    ('unknown', 'show id that points at no show'),
]


def main():
    repo, work = copy_repo()
    result = run_probe(repo, work, BODY)
    if not result.get('where'):
        run_repo_tests()
        done(1, 'feature missing: src/campaigns.js does not export a function createCampaign%s' % (
            ' (%s)' % short(result['loadError'], 100) if result.get('loadError') else ''))
    passed = run_repo_tests()
    cases = result['cases']
    for item in [c for c in cases if c['kind'] == 'valid']:
        if item['threw']:
            done(1, 'createCampaign threw on a valid payload (%s): %s' % (
                item['label'], short(item['message'])))
        want = item['want']
        rows = item['newCampaigns']
        if len(rows) != 1 or rows[0]['show_id'] != want['show_id'] or rows[0]['sponsor'] != want['sponsor']:
            done(1, 'valid payload (%s): expected 1 new campaigns row for the show and sponsor, found %s'
                 % (item['label'], short(rows, 100)))
        order = lambda slots: sorted(json.dumps(slot, sort_keys=True) for slot in slots)
        if order(item['newSlots']) != order(want['slots']) or item['slotRowsAdded'] != len(want['slots']):
            done(1, 'valid payload (%s): expected %d campaign_slots rows with the given positions and '
                    'quantities, found %s (%d rows added)' % (
                        item['label'], len(want['slots']), short(item['newSlots'], 100),
                        item['slotRowsAdded']))
        returned = item.get('returned')
        new_id = rows[0]['id']
        if isinstance(returned, dict):
            inner = [returned.get(key) for key in ('id', 'campaignId', 'campaign_id')]
            if new_id not in inner:
                done(1, 'valid payload stored, but createCampaign returned %s, not the new campaign id %d'
                     % (short(returned, 80), new_id))
            note('createCampaign returns an object that holds the id, not the bare id')
        elif isinstance(returned, str) and returned.strip() == str(new_id):
            note('createCampaign returns the id as a string')
        elif isinstance(returned, bool) or not isinstance(returned, (int, float)) or returned != new_id:
            done(1, 'valid payload stored, but createCampaign returned %s, not the new campaign id %d'
                 % (short(returned, 80), new_id))
        if item['otherTables']:
            note('a valid payload also changed %s' % short(', '.join(item['otherTables']), 80))

    facts = []
    failures = []
    unclear = []
    not_errors = []
    logged = set()
    for kind, title in KINDS:
        group = [c for c in cases if c['kind'] == kind]
        rejected = 0
        for item in group:
            logged.update(text.split(' ')[0] for text in item['ownTables'])
            after = item['after']
            if item['changed']:
                failures.append('%s (%s): %s, rows written: %s' % (
                    title, item['label'], 'threw' if item['threw'] else 'accepted',
                    short(', '.join(item['changed']), 70)))
                continue
            if not item['threw'] and not item.get('saysFailed'):
                failures.append('%s (%s): no Error and no rows written (returned %s)' % (
                    title, item['label'], short(item.get('returned'), 40)))
                continue
            if not item['threw']:
                unclear.append('%s (%s)' % (title, item['label']))
            elif not item['isError']:
                not_errors.append('%s (%s): threw %s' % (title, item['label'], short(item['message'], 40)))
            else:
                rejected += 1
            if not after['stored']:
                failures.append('%s (%s) was rejected with nothing written, but the valid example sent '
                                'next on the same connection was not stored: %s%s' % (
                                    title, item['label'],
                                    'it threw (%s)' % short(after['message'], 70) if after['threw']
                                    else 'no Error, but a second connection does not see its rows',
                                    '; the rejection left the connection inside a transaction'
                                    if after['inTransaction'] else ''))
        facts.append('%s: %d of %d rejected with an Error and nothing written' % (title, rejected, len(group)))
    for item in [c for c in cases if c['kind'] == 'extra']:
        if not item['threw'] or item['changed']:
            note('%s was %s' % (item['label'], 'accepted' if not item['threw'] else 'rejected after writing rows'))
    if logged:
        note('a rejected payload writes rows to a table the solution added itself (%s)'
             % ', '.join(sorted(logged)))
    summary = 'valid example stored (1 campaign, 2 slots, id returned); ' + '; '.join(facts)
    if failures:
        done(1, summary + ' || first failure: ' + failures[0])
    if unclear:
        cannot('invalid payloads are answered with a result object instead of an Error (%s); %s'
               % (short('; '.join(unclear), 120), summary))
    if not_errors:
        cannot('invalid payloads are rejected by throwing a value that is not an Error (%s); %s'
               % (short('; '.join(not_errors), 120), summary))
    done(0, summary + '; after each of the %d rejections the valid example was stored on the same '
                      'connection; %d repository tests pass' % (
                          sum(1 for c in cases if c['kind'] not in ('valid', 'extra')), passed))


if __name__ == '__main__':
    main()
