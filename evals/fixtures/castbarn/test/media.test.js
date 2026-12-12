'use strict';

const test = require('node:test');
const assert = require('node:assert/strict');
const fs = require('node:fs');
const os = require('node:os');
const path = require('node:path');
const { testDb } = require('../scripts/testdb');
const media = require('../src/media');
const { getShow } = require('../src/shows');
const { formatBytes, isoDay } = require('../src/format');

test.beforeEach(() => {
  process.env.CASTBARN_MEDIA = fs.mkdtempSync(path.join(os.tmpdir(), 'castbarn-media-'));
});

test.afterEach(() => {
  fs.rmSync(process.env.CASTBARN_MEDIA, { recursive: true, force: true });
  delete process.env.CASTBARN_MEDIA;
});

test('safeName keeps a readable, flat file name', () => {
  assert.equal(media.safeName('Night Shift (final).PNG'), 'night-shift-final-.png');
  assert.equal(media.safeName('../../etc/passwd'), 'passwd');
  assert.equal(media.safeName('C:\\covers\\Logo.jpg'), 'logo.jpg');
  assert.throws(() => media.safeName('///'), { status: 400 });
});

test('saveCover writes the file and remembers its path on the show', () => {
  const { db, ids, ines } = testDb();
  const data = Buffer.from('not really a png');
  const relPath = media.saveCover(db, ines, ids.shows.fieldNotes, { filename: 'Field Notes.png', data });
  assert.equal(relPath, 'covers/field-notes.png');
  assert.equal(getShow(db, ines, ids.shows.fieldNotes).cover_path, relPath);
  assert.deepEqual(media.readMedia(relPath), data);
});

test('saveCover refuses empty uploads and other studios\' shows', () => {
  const { db, ids, ines, wren } = testDb();
  const cover = (session, data) => media.saveCover(db, session, ids.shows.fieldNotes, { filename: 'a.png', data });
  assert.throws(() => cover(ines, Buffer.alloc(0)), { status: 400 });
  assert.throws(() => cover(wren, Buffer.from('x')), { status: 404 });
});

test('formatBytes and isoDay', () => {
  assert.equal(formatBytes(512), '512 B');
  assert.equal(formatBytes(1536), '1.5 KB');
  assert.equal(formatBytes(2 * 1024 * 1024), '2.0 MB');
  assert.equal(isoDay(new Date('2026-04-12T23:59:00Z')), '2026-04-12');
});
