'use strict';

const test = require('node:test');
const assert = require('node:assert/strict');
const { testDb } = require('../scripts/testdb');
const episodes = require('../src/episodes');
const stats = require('../src/stats');

test('episodes are listed newest first for a show of the studio', () => {
  const { db, ids, ines, wren } = testDb();
  assert.deepEqual(
    episodes.listEpisodes(db, ines, ids.shows.nightShift).map((episode) => episode.title),
    ['Bakers Before Dawn', 'The Lighthouse Keeper']
  );
  assert.throws(() => episodes.listEpisodes(db, wren, ids.shows.nightShift), { status: 404 });
});

test('createEpisode starts a draft owned by the caller', () => {
  const { db, ids, tomas } = testDb();
  const episode = episodes.createEpisode(db, tomas, ids.shows.fieldNotes, {
    title: 'Lichen', notes: 'Recorded outdoors.', durationSeconds: 1200,
  });
  assert.equal(episode.status, 'draft');
  assert.equal(episode.created_by, ids.users.tomas);
  assert.equal(episode.duration_seconds, 1200);
  assert.throws(() => episodes.createEpisode(db, tomas, ids.shows.fieldNotes, {}), { status: 400 });
});

test('publishEpisode stamps the date once', () => {
  const { db, ids, ines } = testDb();
  const published = episodes.publishEpisode(db, ines, ids.episodes.second);
  assert.equal(published.status, 'published');
  assert.ok(published.published_at);
  assert.equal(episodes.publishEpisode(db, ines, ids.episodes.second).published_at,
    published.published_at);
});

test('chapters keep their order and new ones go last', () => {
  const { db, ids, ines } = testDb();
  const chapters = episodes.addChapter(db, ines, ids.episodes.pilot, { title: 'Outtakes', startsAt: 1800 });
  assert.deepEqual(chapters.map((chapter) => chapter.title),
    ['Cold open', 'The lamp room', 'Credits', 'Outtakes']);
  assert.equal(chapters[3].position, 4);
});

test('deleteEpisode removes the episode with its chapters and download counts', () => {
  const { db, ids, ines } = testDb();
  episodes.deleteEpisode(db, ines, ids.episodes.pilot);
  assert.throws(() => episodes.getEpisode(db, ines, ids.episodes.pilot), { status: 404 });
  const left = (table) => db.prepare(`SELECT COUNT(*) AS n FROM ${table} WHERE episode_id = ?`)
    .get(ids.episodes.pilot).n;
  assert.equal(left('chapters'), 0);
  assert.equal(left('download_counts'), 0);
});

test('a later report for the same day replaces the earlier one', () => {
  const { db, ids } = testDb();
  stats.recordDownloads(db, ids.episodes.pilot, '2026-04-12', 200);
  assert.equal(stats.episodeDownloads(db, ids.episodes.pilot), 512);
  assert.equal(stats.episodeDownloads(db, ids.episodes.second), 0);
});
