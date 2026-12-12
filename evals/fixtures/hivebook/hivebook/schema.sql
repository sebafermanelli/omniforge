CREATE TABLE IF NOT EXISTS members (
    id        INTEGER PRIMARY KEY,
    name      TEXT NOT NULL,           -- as written on the membership form
    village   TEXT NOT NULL,
    joined_on TEXT NOT NULL            -- ISO date
);

CREATE TABLE IF NOT EXISTS hives (
    id         INTEGER PRIMARY KEY,
    tag        TEXT NOT NULL UNIQUE,   -- painted on the hive, e.g. H-014
    member_id  INTEGER NOT NULL REFERENCES members(id),
    apiary     TEXT NOT NULL,
    queen_year INTEGER
);

CREATE TABLE IF NOT EXISTS inspections (
    id           INTEGER PRIMARY KEY,
    hive_id      INTEGER NOT NULL REFERENCES hives(id),
    inspected_on TEXT NOT NULL,        -- ISO date
    brood_frames INTEGER NOT NULL,
    varroa_count INTEGER NOT NULL DEFAULT 0,   -- mites per 100 bees (sugar roll)
    beetle_count INTEGER NOT NULL DEFAULT 0,   -- small hive beetles seen
    notes        TEXT NOT NULL DEFAULT ''
);

CREATE TABLE IF NOT EXISTS harvests (
    id           INTEGER PRIMARY KEY,
    hive_id      INTEGER NOT NULL REFERENCES hives(id),
    harvested_on TEXT NOT NULL,        -- ISO date
    weight_kg    REAL NOT NULL,
    price_per_kg REAL NOT NULL         -- price the co-op paid that day
);
