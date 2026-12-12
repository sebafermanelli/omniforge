CREATE TABLE chapters (
  id INTEGER PRIMARY KEY,
  name TEXT NOT NULL UNIQUE,
  created_at TEXT NOT NULL
);

CREATE TABLE members (
  id INTEGER PRIMARY KEY,
  chapter_id INTEGER NOT NULL REFERENCES chapters(id),
  email TEXT NOT NULL,
  name TEXT NOT NULL,
  role TEXT NOT NULL DEFAULT 'counter',
  password_hash TEXT,
  created_at TEXT NOT NULL
);
CREATE INDEX idx_members_chapter ON members(chapter_id);

CREATE TABLE sessions (
  token TEXT PRIMARY KEY,
  member_id INTEGER NOT NULL REFERENCES members(id) ON DELETE CASCADE,
  chapter_id INTEGER NOT NULL,
  role TEXT NOT NULL,
  expires_at TEXT NOT NULL
);

CREATE TABLE sites (
  id INTEGER PRIMARY KEY,
  chapter_id INTEGER NOT NULL REFERENCES chapters(id),
  code TEXT NOT NULL,
  name TEXT NOT NULL
);
CREATE INDEX idx_sites_chapter ON sites(chapter_id);

CREATE TABLE species (
  id INTEGER PRIMARY KEY,
  code TEXT NOT NULL,
  common_name TEXT NOT NULL
);

CREATE TABLE surveys (
  id INTEGER PRIMARY KEY,
  site_id INTEGER NOT NULL REFERENCES sites(id),
  observer_id INTEGER,
  started_at TEXT NOT NULL,
  status TEXT NOT NULL DEFAULT 'open'
);
CREATE INDEX idx_surveys_site ON surveys(site_id);

CREATE TABLE sightings (
  id INTEGER PRIMARY KEY,
  survey_id INTEGER NOT NULL REFERENCES surveys(id),
  species_id INTEGER NOT NULL REFERENCES species(id),
  count INTEGER NOT NULL,
  noted_at TEXT NOT NULL
);
CREATE INDEX idx_sightings_survey ON sightings(survey_id);
