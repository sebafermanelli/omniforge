'use strict';

// Demo data: two studios with a few shows each. Used by `npm run seed` for the
// local database and by the tests (on an in-memory database).
const { hashPassword } = require('../src/sessions');

const DEMO_PASSWORD = 'demo-pass';

function seedDemo(db) {
  const insert = (sql, ...values) => Number(db.prepare(sql).run(...values).lastInsertRowid);
  const passwordHash = hashPassword(DEMO_PASSWORD);
  const studio = (name, minutes) => insert(
    'INSERT INTO studios (name, transcript_minutes) VALUES (?, ?)', name, minutes);
  const user = (studioId, email, name, role) => insert(
    'INSERT INTO users (studio_id, email, name, role, password_hash) VALUES (?, ?, ?, ?, ?)',
    studioId, email, name, role, passwordHash);
  const show = (studioId, title) => insert(
    'INSERT INTO shows (studio_id, title, created_at) VALUES (?, ?, ?)',
    studioId, title, '2026-03-02T09:00:00.000Z');
  const episode = (showId, userId, title, seconds, status) => insert(
    `INSERT INTO episodes (show_id, title, duration_seconds, status, created_by, published_at)
     VALUES (?, ?, ?, ?, ?, ?)`,
    showId, title, seconds, status, userId,
    status === 'published' ? '2026-04-11T07:30:00.000Z' : null);
  const chapter = db.prepare(
    'INSERT INTO chapters (episode_id, position, title, starts_at) VALUES (?, ?, ?, ?)');
  const downloads = db.prepare(
    'INSERT INTO download_counts (episode_id, day, downloads) VALUES (?, ?, ?)');
  const slot = db.prepare(
    'INSERT INTO campaign_slots (campaign_id, position, quantity) VALUES (?, ?, ?)');

  const lantern = studio('Lantern Audio', 240);
  const saltmarsh = studio('Saltmarsh Radio', 60);
  const ines = user(lantern, 'ines@lantern.example', 'Ines Okafor', 'owner');
  const tomas = user(lantern, 'tomas@lantern.example', 'Tomas Lind', 'editor');
  const wren = user(saltmarsh, 'wren@saltmarsh.example', 'Wren Abara', 'owner');

  const nightShift = show(lantern, 'Night Shift Stories');
  const fieldNotes = show(lantern, 'Field Notes');
  const tideTable = show(saltmarsh, 'The Tide Table');

  const pilot = episode(nightShift, ines, 'The Lighthouse Keeper', 1830, 'published');
  const second = episode(nightShift, tomas, 'Bakers Before Dawn', 2105, 'draft');
  const marsh = episode(tideTable, wren, 'Low Water', 1512, 'published');
  episode(fieldNotes, tomas, 'Moss', 940, 'draft');

  chapter.run(pilot, 1, 'Cold open', 0);
  chapter.run(pilot, 2, 'The lamp room', 95);
  chapter.run(pilot, 3, 'Credits', 1760);
  chapter.run(marsh, 1, 'Mudflats', 0);
  downloads.run(pilot, '2026-04-11', 312);
  downloads.run(pilot, '2026-04-12', 187);
  downloads.run(marsh, '2026-04-12', 64);

  const campaign = insert('INSERT INTO campaigns (show_id, sponsor, created_at) VALUES (?, ?, ?)',
    nightShift, 'Harbor Tea', '2026-04-01T10:00:00.000Z');
  slot.run(campaign, 'pre-roll', 4);
  slot.run(campaign, 'mid-roll', 2);
  db.prepare('UPDATE studios SET featured_show_id = ? WHERE id = ?').run(nightShift, lantern);

  return {
    studios: { lantern, saltmarsh },
    users: { ines, tomas, wren },
    shows: { nightShift, fieldNotes, tideTable },
    episodes: { pilot, second, marsh },
    campaign,
  };
}

module.exports = { seedDemo, DEMO_PASSWORD };
