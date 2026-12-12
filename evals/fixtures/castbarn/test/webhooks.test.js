'use strict';

const test = require('node:test');
const assert = require('node:assert/strict');
const { testDb } = require('../scripts/testdb');
const { handleWebhook } = require('../src/webhooks');
const { getStudio } = require('../src/studios');
const { getEpisode } = require('../src/episodes');
const { episodeDownloads } = require('../src/stats');
const { dispatch } = require('../src/server');

test('transcript.completed marks the episode and charges the minutes', () => {
  const { db, ids, ines } = testDb();
  const answer = handleWebhook(db, {
    id: 'evt_tr_1', type: 'transcript.completed', episodeId: ids.episodes.second, minutes: 36,
  });
  assert.deepEqual(answer, { ok: true });
  assert.equal(getEpisode(db, ines, ids.episodes.second).transcript_status, 'ready');
  assert.equal(getStudio(db, ines).transcript_minutes, 204);
});

test('downloads.reported stores the day total', () => {
  const { db, ids } = testDb();
  handleWebhook(db, {
    id: 'evt_dl_1', type: 'downloads.reported', episodeId: ids.episodes.second, day: '2026-04-13', downloads: 41,
  });
  assert.equal(episodeDownloads(db, ids.episodes.second), 41);
});

test('unknown types are acknowledged, malformed events are refused', () => {
  const { db } = testDb();
  assert.deepEqual(handleWebhook(db, { id: 'evt_x', type: 'something.else' }), { ok: true, ignored: true });
  assert.throws(() => handleWebhook(db, { type: 'transcript.completed' }), { status: 400 });
  const answer = dispatch(db, { method: 'POST', pathname: '/webhooks', token: null, body: {} });
  assert.equal(answer.status, 400);
});
