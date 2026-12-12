'use strict';

const test = require('node:test');
const assert = require('node:assert/strict');
const { freshDb } = require('./helpers');
const { login, getSession, logout, hashPassword, verifyPassword } = require('../src/auth');
const { addSite } = require('../src/sites');
const { listMembers, ROLES } = require('../src/members');
const { createChapter } = require('../src/chapters');

test('passwords are salted and verified', () => {
  const stored = hashPassword('reed-bunting');
  assert.notEqual(stored, hashPassword('reed-bunting'));
  assert.equal(verifyPassword('reed-bunting', stored), true);
  assert.equal(verifyPassword('reed-warbler', stored), false);
});

test('login returns a session with the member, chapter and role', () => {
  const db = freshDb();
  const session = login(db, 'ines@marshlane.example', 'reed-bunting');
  assert.equal(session.memberId, 1);
  assert.equal(session.chapterId, 1);
  assert.equal(session.role, 'admin');
  assert.deepEqual(getSession(db, session.token), session);
  logout(db, session.token);
  assert.equal(getSession(db, session.token), null);
});

test('login refuses a wrong password', () => {
  const db = freshDb();
  assert.throws(() => login(db, 'ines@marshlane.example', 'nope'), /invalid email or password/);
  assert.throws(() => login(db, 'nobody@marshlane.example', 'reed-bunting'), /invalid email or password/);
});

test('a chapter starts with its admin and names are not reused', () => {
  const db = freshDb();
  const members = listMembers(db, 1);
  assert.equal(members.length, 1);
  assert.equal(members[0].role, 'admin');
  assert.ok(ROLES.includes(members[0].role));
  assert.throws(
    () => createChapter(db, { name: 'Marsh Lane', adminEmail: 'x@y.example', adminName: 'X', password: 'pw' }),
    /already in use/
  );
});

test('counters cannot add sites', () => {
  const db = freshDb();
  const admin = login(db, 'ines@marshlane.example', 'reed-bunting');
  assert.equal(addSite(db, admin, { code: 'REED', name: 'Reed Bed North' }).chapter_id, 1);
  assert.throws(() => addSite(db, { ...admin, role: 'counter' }, { code: 'QUAY', name: 'Stone Quay' }), /only admins/);
});
