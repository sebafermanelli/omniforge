'use strict';

const { now } = require('./db');

// Bulk load from the yearly sign-up spreadsheet: rows of { email, name }.
function importObservers(db, rows) {
  const insert = db.prepare('INSERT INTO observers (email, name, joined_at) VALUES (?, ?, ?)');
  let added = 0;
  for (const row of rows) {
    if (!row.email || !row.name) continue;
    insert.run(row.email, row.name, now());
    added += 1;
  }
  return added;
}

function getObserver(db, id) {
  return db.prepare('SELECT * FROM observers WHERE id = ?').get(id) || null;
}

function findObserverByEmail(db, email) {
  return db.prepare('SELECT * FROM observers WHERE email = ?').get(email) || null;
}

module.exports = { importObservers, getObserver, findObserverByEmail };
