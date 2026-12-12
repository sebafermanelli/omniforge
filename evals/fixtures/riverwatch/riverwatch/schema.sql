-- riverwatch schema. Loaded once into an empty database (python3 -m riverwatch init).

CREATE TABLE stations (
    id              serial PRIMARY KEY,
    code            text NOT NULL UNIQUE,          -- "ALD-2": three letters of the river, a number
    river           text NOT NULL,
    km              numeric(6,1) NOT NULL,         -- distance from the mouth
    datum_offset_cm integer NOT NULL DEFAULT 0,    -- added to every raw value
    retired_at      timestamptz
);

CREATE TABLE readings (
    station_id integer NOT NULL REFERENCES stations (id),
    taken_at   timestamptz NOT NULL,
    raw_cm     integer NOT NULL,                   -- what the sensor sent
    level_cm   integer NOT NULL,                   -- raw_cm + the offset in force at the time
    PRIMARY KEY (station_id, taken_at)
);

CREATE TABLE thresholds (
    station_id integer PRIMARY KEY REFERENCES stations (id),
    watch_cm   integer NOT NULL,
    flood_cm   integer NOT NULL,
    CHECK (watch_cm < flood_cm)
);

CREATE TABLE alerts (
    id         serial PRIMARY KEY,
    station_id integer NOT NULL REFERENCES stations (id),
    level      text NOT NULL CHECK (level IN ('watch', 'flood')),
    raised_at  timestamptz NOT NULL,
    cleared_at timestamptz,
    peak_cm    integer NOT NULL
);
-- at most one open alert per station
CREATE UNIQUE INDEX alerts_one_open ON alerts (station_id) WHERE cleared_at IS NULL;

CREATE TABLE calibrations (
    id            serial PRIMARY KEY,
    station_id    integer NOT NULL REFERENCES stations (id),
    applied_at    timestamptz NOT NULL DEFAULT now(),
    reference_cm  integer NOT NULL,                -- what the crew read on the staff gauge
    old_offset_cm integer NOT NULL,
    new_offset_cm integer NOT NULL
);

CREATE TABLE daily_levels (
    station_id integer NOT NULL REFERENCES stations (id),
    day        date NOT NULL,
    min_cm     integer NOT NULL,
    max_cm     integer NOT NULL,
    mean_cm    numeric(7,1) NOT NULL,
    samples    integer NOT NULL,
    PRIMARY KEY (station_id, day)
);
