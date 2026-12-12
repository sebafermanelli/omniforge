'use strict';

function getSpecies(db, id) {
  return db.prepare('SELECT * FROM species WHERE id = ?').get(id) || null;
}

function findSpeciesByCode(db, code) {
  return db.prepare('SELECT * FROM species WHERE code = ?').get(code) || null;
}

function listSpecies(db) {
  return db.prepare('SELECT * FROM species ORDER BY common_name').all();
}

module.exports = { getSpecies, findSpeciesByCode, listSpecies };
