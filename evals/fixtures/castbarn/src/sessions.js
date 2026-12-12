'use strict';

const crypto = require('node:crypto');
const { unauthorized, forbidden } = require('./errors');

const SESSION_DAYS = 14;

function hashPassword(password, salt = crypto.randomBytes(8).toString('hex')) {
  const hash = crypto.scryptSync(password, salt, 32, { N: 1024 }).toString('hex');
  return `${salt}:${hash}`;
}

function checkPassword(password, stored) {
  const [salt] = stored.split(':');
  const candidate = hashPassword(password, salt);
  return crypto.timingSafeEqual(Buffer.from(candidate), Buffer.from(stored));
}

function startSession(db, userId) {
  const token = crypto.randomBytes(24).toString('hex');
  const expiresAt = new Date(Date.now() + SESSION_DAYS * 86400000).toISOString();
  db.prepare('INSERT INTO sessions (token, user_id, expires_at) VALUES (?, ?, ?)')
    .run(token, userId, expiresAt);
  return token;
}

function login(db, email, password) {
  const user = db.prepare('SELECT id, password_hash FROM users WHERE email = ?').get(email);
  if (!user || !checkPassword(String(password), user.password_hash)) {
    throw unauthorized('wrong email or password');
  }
  return startSession(db, user.id);
}

// Turns a bearer token into the session object every handler receives:
// { token, userId, studioId, role }. Returns null for unknown or expired tokens.
function resolveSession(db, token) {
  if (!token) return null;
  const row = db.prepare(
    `SELECT s.token, s.expires_at, u.id AS user_id, u.studio_id, u.role
       FROM sessions s JOIN users u ON u.id = s.user_id
      WHERE s.token = ?`
  ).get(token);
  if (!row || row.expires_at < new Date().toISOString()) return null;
  return { token: row.token, userId: row.user_id, studioId: row.studio_id, role: row.role };
}

function requireSession(session) {
  if (!session || !session.userId) throw unauthorized();
  return session;
}

function requireOwner(session) {
  requireSession(session);
  if (session.role !== 'owner') throw forbidden('only a studio owner can do this');
  return session;
}

module.exports = { hashPassword, startSession, login, resolveSession, requireSession, requireOwner };
