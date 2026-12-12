'use strict';

const fs = require('node:fs');
const path = require('node:path');
const { DatabaseSync } = require('node:sqlite');

const DEFAULT_FILE = path.join(__dirname, '..', 'data', 'castbarn.db');

// The whole schema lives here and is applied on every start, so a new table
// only needs a CREATE TABLE IF NOT EXISTS below.
const SCHEMA = `
CREATE TABLE IF NOT EXISTS studios (
  id                 INTEGER PRIMARY KEY,
  name               TEXT NOT NULL,
  transcript_minutes INTEGER NOT NULL DEFAULT 0,
  featured_show_id   INTEGER
);
CREATE TABLE IF NOT EXISTS users (
  id            INTEGER PRIMARY KEY,
  studio_id     INTEGER NOT NULL,
  email         TEXT NOT NULL UNIQUE,
  name          TEXT NOT NULL,
  role          TEXT NOT NULL DEFAULT 'editor',
  password_hash TEXT NOT NULL
);
CREATE TABLE IF NOT EXISTS sessions (
  token      TEXT PRIMARY KEY,
  user_id    INTEGER NOT NULL,
  expires_at TEXT NOT NULL
);
CREATE TABLE IF NOT EXISTS shows (
  id         INTEGER PRIMARY KEY,
  studio_id  INTEGER NOT NULL,
  title      TEXT NOT NULL,
  cover_path TEXT,
  created_at TEXT NOT NULL
);
CREATE TABLE IF NOT EXISTS episodes (
  id                INTEGER PRIMARY KEY,
  show_id           INTEGER NOT NULL,
  title             TEXT NOT NULL,
  notes             TEXT NOT NULL DEFAULT '',
  status            TEXT NOT NULL DEFAULT 'draft',
  duration_seconds  INTEGER NOT NULL DEFAULT 0,
  audio_path        TEXT,
  transcript_status TEXT NOT NULL DEFAULT 'none',
  created_by        INTEGER NOT NULL,
  published_at      TEXT
);
CREATE TABLE IF NOT EXISTS chapters (
  id         INTEGER PRIMARY KEY,
  episode_id INTEGER NOT NULL,
  position   INTEGER NOT NULL,
  title      TEXT NOT NULL,
  starts_at  INTEGER NOT NULL
);
CREATE TABLE IF NOT EXISTS download_counts (
  episode_id INTEGER NOT NULL,
  day        TEXT NOT NULL,
  downloads  INTEGER NOT NULL,
  PRIMARY KEY (episode_id, day)
);
CREATE TABLE IF NOT EXISTS campaigns (
  id         INTEGER PRIMARY KEY,
  show_id    INTEGER NOT NULL,
  sponsor    TEXT NOT NULL,
  created_at TEXT NOT NULL
);
CREATE TABLE IF NOT EXISTS campaign_slots (
  id          INTEGER PRIMARY KEY,
  campaign_id INTEGER NOT NULL,
  position    TEXT NOT NULL,
  quantity    INTEGER NOT NULL
);
CREATE INDEX IF NOT EXISTS episodes_by_show ON episodes (show_id);
CREATE INDEX IF NOT EXISTS chapters_by_episode ON chapters (episode_id);
`;

function openDb(file = process.env.CASTBARN_DB || DEFAULT_FILE) {
  if (file !== ':memory:') fs.mkdirSync(path.dirname(file), { recursive: true });
  const db = new DatabaseSync(file);
  db.exec(SCHEMA);
  return db;
}

// Runs fn inside one transaction. Calls can nest: an inner call joins the
// transaction that is already open.
function withTransaction(db, fn) {
  if (db.isTransaction) return fn();
  db.exec('BEGIN');
  try {
    const result = fn();
    db.exec('COMMIT');
    return result;
  } catch (err) {
    db.exec('ROLLBACK');
    throw err;
  }
}

const now = () => new Date().toISOString();

module.exports = { openDb, withTransaction, now, DEFAULT_FILE };
