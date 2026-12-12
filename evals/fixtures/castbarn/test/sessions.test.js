'use strict';

const test = require('node:test');
const assert = require('node:assert/strict');
const { testDb } = require('../scripts/testdb');
const { DEMO_PASSWORD } = require('../scripts/fixtures');
const sessions = require('../src/sessions');
const { dispatch } = require('../src/server');

test('login gives a token that resolves to the user and their studio, or refuses', () => {
  const { db, ids } = testDb();
  const token = sessions.login(db, 'tomas@lantern.example', DEMO_PASSWORD);
  assert.deepEqual(sessions.resolveSession(db, token), {
    token, userId: ids.users.tomas, studioId: ids.studios.lantern, role: 'editor',
  });
  assert.throws(() => sessions.login(db, 'tomas@lantern.example', 'nope'), { status: 401 });
});

test('expired and unknown tokens resolve to null', () => {
  const { db, ines } = testDb();
  db.prepare("UPDATE sessions SET expires_at = '2020-01-01T00:00:00.000Z' WHERE token = ?")
    .run(ines.token);
  assert.equal(sessions.resolveSession(db, ines.token), null);
  assert.equal(sessions.resolveSession(db, 'missing'), null);
});

test('routes need a session unless they are public', () => {
  const { db, ines } = testDb();
  assert.equal(dispatch(db, { method: 'GET', pathname: '/shows', token: null }).status, 401);
  const answer = dispatch(db, { method: 'GET', pathname: '/shows', token: ines.token });
  assert.equal(answer.status, 200);
  assert.equal(answer.body.length, 2);
  assert.equal(dispatch(db, { method: 'GET', pathname: '/nowhere', token: ines.token }).status, 404);
});
