'use strict';

// What every test starts from: an in-memory database with the demo data and
// one session per demo user.
const { openDb } = require('../src/db');
const { startSession, resolveSession } = require('../src/sessions');
const { seedDemo } = require('./fixtures');

function testDb() {
  const db = openDb(':memory:');
  const ids = seedDemo(db);
  const sessionFor = (userId) => resolveSession(db, startSession(db, userId));
  return {
    db,
    ids,
    ines: sessionFor(ids.users.ines),
    tomas: sessionFor(ids.users.tomas),
    wren: sessionFor(ids.users.wren),
  };
}

module.exports = { testDb };
