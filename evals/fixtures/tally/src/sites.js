'use strict';

function addSite(db, session, { code, name }) {
  if (session.role !== 'admin' && session.role !== 'compiler') {
    throw new Error('only admins and compilers can add sites');
  }
  if (!code || !name) throw new Error('site code and name are required');
  const result = db
    .prepare('INSERT INTO sites (chapter_id, code, name) VALUES (?, ?, ?)')
    .run(session.chapterId, code, name);
  return getSite(db, Number(result.lastInsertRowid));
}

function getSite(db, id) {
  return db.prepare('SELECT * FROM sites WHERE id = ?').get(id) || null;
}

function listSites(db, chapterId) {
  return db.prepare('SELECT * FROM sites WHERE chapter_id = ? ORDER BY name').all(chapterId);
}

module.exports = { addSite, getSite, listSites };
