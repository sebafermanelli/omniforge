'use strict';

// Builds a small demo database at data/tally.db (or the path given as argument).
// Demo logins all use the password "heron-demo".

const fs = require('node:fs');
const { openDatabase, DEFAULT_PATH } = require('../src/db');
const { createChapter } = require('../src/chapters');
const { hashPassword } = require('../src/auth');
const { importObservers } = require('../src/observers');

const SPECIES = [
  ['MALL', 'Mallard'], ['COOT', 'Eurasian Coot'], ['GRHE', 'Grey Heron'], ['KING', 'Common Kingfisher'],
  ['MOOR', 'Common Moorhen'], ['TUDU', 'Tufted Duck'], ['MUSW', 'Mute Swan'], ['GCGR', 'Great Crested Grebe'],
  ['REWA', 'Reed Warbler'], ['LAPW', 'Northern Lapwing'], ['CORM', 'Great Cormorant'], ['TEAL', 'Eurasian Teal'],
];
const SITES = [['MILL', 'Mill Pond'], ['WEIR', 'Old Weir'], ['REED', 'Reed Bed North'], ['QUAY', 'Stone Quay']];

function seed(file = DEFAULT_PATH) {
  if (file !== ':memory:' && fs.existsSync(file)) fs.rmSync(file);
  const db = openDatabase(file);
  let state = 20240501;
  const rand = (n) => {
    state = (state * 1103515245 + 12345) % 2147483648;
    return Math.floor(state / 65536) % n;
  };

  const password = 'heron-demo';
  createChapter(db, { name: 'Marsh Lane', adminEmail: 'ines@marshlane.example', adminName: 'Ines Okafor', password });
  createChapter(db, { name: 'High Ridge', adminEmail: 'Tomas@HighRidge.example', adminName: 'Tomas Lindqvist', password });
  const addMember = db.prepare(
    'INSERT INTO members (chapter_id, email, name, role, password_hash, created_at) VALUES (?, ?, ?, ?, ?, ?)'
  );
  const hash = hashPassword(password);
  addMember.run(1, 'bram@marshlane.example', 'Bram Achterberg', 'compiler', hash, '2023-02-11T09:00:00.000Z');
  addMember.run(1, 'Noor.Haddad@marshlane.example', 'Noor Haddad', 'counter', hash, '2023-03-02T09:00:00.000Z');
  addMember.run(2, 'yuki@highridge.example', 'Yuki Tanabe', 'counter', hash, '2023-05-20T09:00:00.000Z');

  const addSpecies = db.prepare('INSERT INTO species (code, common_name) VALUES (?, ?)');
  SPECIES.forEach(([code, name]) => addSpecies.run(code, name));
  const addSite = db.prepare('INSERT INTO sites (chapter_id, code, name) VALUES (?, ?, ?)');
  SITES.forEach(([code, name], i) => addSite.run(i < 3 ? 1 : 2, code, name));

  importObservers(db, [
    { email: 'Greta.Holm@example.org', name: 'Greta Holm' },
    { email: 'p.duarte@example.org', name: 'Paulo Duarte' },
    { email: 'SAMIRA@example.net', name: 'Samira Aziz' },
  ]);

  const addSurvey = db.prepare('INSERT INTO surveys (site_id, observer_id, started_at, status) VALUES (?, ?, ?, ?)');
  const addSighting = db.prepare(
    'INSERT INTO sightings (survey_id, species_id, count, noted_at, ring_code) VALUES (?, ?, ?, ?, ?)'
  );
  db.exec('BEGIN');
  for (let i = 0; i < 240; i += 1) {
    const day = new Date(Date.UTC(2023, 0, 1 + i * 2, 6, rand(60))).toISOString();
    const survey = addSurvey.run(1 + rand(SITES.length - 1), 1 + rand(3), day, i < 230 ? 'closed' : 'open');
    const lines = 3 + rand(8);
    for (let j = 0; j < lines; j += 1) {
      const ring = rand(50) === 0 ? `NL${100000 + rand(40)}` : null;
      addSighting.run(Number(survey.lastInsertRowid), 1 + rand(SPECIES.length), ring ? 1 : 1 + rand(30), day, ring);
    }
  }
  db.exec('COMMIT');
  return db;
}

if (require.main === module) {
  const db = seed(process.argv[2]);
  const count = (table) => db.prepare(`SELECT COUNT(*) AS n FROM ${table}`).get().n;
  console.log(`seeded: ${count('surveys')} surveys, ${count('sightings')} sightings`);
}

module.exports = { seed };
