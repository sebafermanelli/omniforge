'use strict';

const { now } = require('./db');
const { badRequest, notFound } = require('./errors');
const { requireSession, requireOwner } = require('./sessions');

function listShows(db, session) {
  requireSession(session);
  return db.prepare(
    `SELECT s.id, s.title, s.cover_path, s.created_at,
            (SELECT COUNT(*) FROM episodes e WHERE e.show_id = s.id) AS episode_count
       FROM shows s
      WHERE s.studio_id = ?
      ORDER BY s.title`
  ).all(session.studioId);
}

function getShow(db, session, showId) {
  requireSession(session);
  const show = db.prepare('SELECT * FROM shows WHERE id = ? AND studio_id = ?')
    .get(showId, session.studioId);
  if (!show) throw notFound('show');
  return show;
}

function createShow(db, session, { title }) {
  requireOwner(session);
  if (typeof title !== 'string' || !title.trim()) throw badRequest('title is required');
  const result = db.prepare('INSERT INTO shows (studio_id, title, created_at) VALUES (?, ?, ?)')
    .run(session.studioId, title.trim(), now());
  return getShow(db, session, Number(result.lastInsertRowid));
}

function renameShow(db, session, showId, title) {
  requireOwner(session);
  if (typeof title !== 'string' || !title.trim()) throw badRequest('title is required');
  const show = getShow(db, session, showId);
  db.prepare('UPDATE shows SET title = ? WHERE id = ?').run(title.trim(), show.id);
  return getShow(db, session, show.id);
}

module.exports = { listShows, getShow, createShow, renameShow };
