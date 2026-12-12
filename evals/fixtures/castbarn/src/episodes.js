'use strict';

const { withTransaction, now } = require('./db');
const { badRequest, notFound } = require('./errors');
const { requireSession } = require('./sessions');
const { getShow } = require('./shows');

function listEpisodes(db, session, showId) {
  const show = getShow(db, session, showId);
  return db.prepare(
    `SELECT id, title, status, duration_seconds, published_at
       FROM episodes WHERE show_id = ? ORDER BY id DESC`
  ).all(show.id);
}

function getEpisode(db, session, episodeId) {
  requireSession(session);
  const episode = db.prepare('SELECT * FROM episodes WHERE id = ?').get(episodeId);
  if (!episode) throw notFound('episode');
  return episode;
}

function createEpisode(db, session, showId, { title, notes = '', durationSeconds = 0 }) {
  const show = getShow(db, session, showId);
  if (!title) throw badRequest('title is required');
  const result = db.prepare(
    `INSERT INTO episodes (show_id, title, notes, duration_seconds, created_by)
     VALUES (?, ?, ?, ?, ?)`
  ).run(show.id, title, notes, durationSeconds, session.userId);
  return getEpisode(db, session, Number(result.lastInsertRowid));
}

function publishEpisode(db, session, episodeId) {
  const episode = getEpisode(db, session, episodeId);
  if (episode.status === 'published') return episode;
  db.prepare("UPDATE episodes SET status = 'published', published_at = ? WHERE id = ?")
    .run(now(), episode.id);
  return getEpisode(db, session, episode.id);
}

function listChapters(db, session, episodeId) {
  const episode = getEpisode(db, session, episodeId);
  return db.prepare(
    'SELECT id, position, title, starts_at FROM chapters WHERE episode_id = ? ORDER BY position'
  ).all(episode.id);
}

function addChapter(db, session, episodeId, { title, startsAt }) {
  const episode = getEpisode(db, session, episodeId);
  const { next } = db.prepare(
    'SELECT COALESCE(MAX(position), 0) + 1 AS next FROM chapters WHERE episode_id = ?'
  ).get(episode.id);
  db.prepare('INSERT INTO chapters (episode_id, position, title, starts_at) VALUES (?, ?, ?, ?)')
    .run(episode.id, next, title, startsAt);
  return listChapters(db, session, episode.id);
}

function deleteEpisode(db, session, episodeId) {
  const episode = getEpisode(db, session, episodeId);
  withTransaction(db, () => {
    db.prepare('DELETE FROM chapters WHERE episode_id = ?').run(episode.id);
    db.prepare('DELETE FROM download_counts WHERE episode_id = ?').run(episode.id);
    db.prepare('DELETE FROM episodes WHERE id = ?').run(episode.id);
  });
}

module.exports = {
  listEpisodes, getEpisode, createEpisode, publishEpisode, listChapters, addChapter, deleteEpisode,
};
