'use strict';

// Fills an empty local database with the demo data: `npm run seed`.
const { openDb, DEFAULT_FILE } = require('../src/db');
const { seedDemo, DEMO_PASSWORD } = require('./fixtures');

const db = openDb();
const { count } = db.prepare('SELECT COUNT(*) AS count FROM studios').get();
if (count > 0) {
  console.log('database already has data, nothing to do');
} else {
  seedDemo(db);
  console.log(`seeded ${process.env.CASTBARN_DB || DEFAULT_FILE}`);
  console.log(`sign in as ines@lantern.example / ${DEMO_PASSWORD}`);
}
db.close();
