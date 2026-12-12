'use strict';

const { now } = require('./db');
const { hashPassword } = require('./auth');

// A chapter always starts with one admin: the person who registered it.
function createChapter(db, { name, adminEmail, adminName, password }) {
  if (!name || !name.trim()) throw new Error('chapter name is required');
  const taken = db.prepare('SELECT id FROM chapters WHERE name = ?').get(name);
  if (taken) throw new Error('chapter name already in use');
  const chapter = db
    .prepare('INSERT INTO chapters (name, created_at) VALUES (?, ?)')
    .run(name, now());
  const chapterId = Number(chapter.lastInsertRowid);
  db.prepare(
    'INSERT INTO members (chapter_id, email, name, role, password_hash, created_at) VALUES (?, ?, ?, ?, ?, ?)'
  ).run(chapterId, adminEmail, adminName, 'admin', hashPassword(password), now());
  return getChapter(db, chapterId);
}

function getChapter(db, id) {
  return db.prepare('SELECT * FROM chapters WHERE id = ?').get(id) || null;
}

module.exports = { createChapter, getChapter };
