'use strict';

const ROLES = ['admin', 'compiler', 'counter'];

function getMember(db, id) {
  const row = db
    .prepare('SELECT id, chapter_id, email, name, role, created_at FROM members WHERE id = ?')
    .get(id);
  return row || null;
}

function listMembers(db, chapterId) {
  return db
    .prepare(
      'SELECT id, chapter_id, email, name, role, created_at FROM members WHERE chapter_id = ? ORDER BY name'
    )
    .all(chapterId);
}

module.exports = { ROLES, getMember, listMembers };
