'use strict';

const { openDatabase } = require('../src/db');
const { createChapter } = require('../src/chapters');

// An in-memory database with one chapter, its admin, two sites and three species.
function freshDb() {
  const db = openDatabase(':memory:');
  createChapter(db, {
    name: 'Marsh Lane',
    adminEmail: 'ines@marshlane.example',
    adminName: 'Ines Okafor',
    password: 'reed-bunting',
  });
  db.exec(`
    INSERT INTO sites (chapter_id, code, name) VALUES (1, 'MILL', 'Mill Pond'), (1, 'WEIR', 'Old Weir');
    INSERT INTO species (code, common_name) VALUES ('MALL', 'Mallard'), ('COOT', 'Eurasian Coot'), ('GRHE', 'Grey Heron');
  `);
  return db;
}

module.exports = { freshDb };
