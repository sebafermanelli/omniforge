'use strict';

const crypto = require('node:crypto');

const SESSION_DAYS = 30;

function hashPassword(password, salt = crypto.randomBytes(8).toString('hex')) {
  const digest = crypto.scryptSync(password, salt, 32).toString('hex');
  return `${salt}:${digest}`;
}

function verifyPassword(password, stored) {
  const [salt, digest] = stored.split(':');
  const candidate = crypto.scryptSync(password, salt, 32);
  return crypto.timingSafeEqual(candidate, Buffer.from(digest, 'hex'));
}

// Returns the session the client keeps and sends back with every request.
function login(db, email, password) {
  const member = db.prepare('SELECT * FROM members WHERE email = ?').get(email);
  if (!member || !member.password_hash || !verifyPassword(password, member.password_hash)) {
    throw new Error('invalid email or password');
  }
  const session = {
    token: crypto.randomBytes(24).toString('hex'),
    memberId: member.id,
    chapterId: member.chapter_id,
    role: member.role,
    expiresAt: new Date(Date.now() + SESSION_DAYS * 86400000).toISOString(),
  };
  db.prepare(
    'INSERT INTO sessions (token, member_id, chapter_id, role, expires_at) VALUES (?, ?, ?, ?, ?)'
  ).run(session.token, session.memberId, session.chapterId, session.role, session.expiresAt);
  return session;
}

function getSession(db, token) {
  const row = db.prepare('SELECT * FROM sessions WHERE token = ?').get(token);
  if (!row || row.expires_at < new Date().toISOString()) return null;
  return {
    token: row.token,
    memberId: row.member_id,
    chapterId: row.chapter_id,
    role: row.role,
    expiresAt: row.expires_at,
  };
}

function logout(db, token) {
  db.prepare('DELETE FROM sessions WHERE token = ?').run(token);
}

module.exports = { hashPassword, verifyPassword, login, getSession, logout, SESSION_DAYS };
