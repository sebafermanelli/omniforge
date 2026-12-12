# riverwatch

Water levels from a network of river gauging stations: the loggers send batches of samples,
riverwatch stores them, keeps a daily summary and raises watch and flood alerts.

Python 3 standard library only. PostgreSQL is reached through the `psql` command line (the
gauge hosts have no Python driver), so `psql` must be on the `PATH`. Host, port and user are
the standard `PGHOST`, `PGPORT` and `PGUSER` environment variables; nothing in the code repeats
them. The database name is `riverwatch`, or `RIVERWATCH_DB` when that variable is set.

## Commands

    python3 -m riverwatch init                 # create the database and load the schema
    python3 -m riverwatch status               # stations, newest level, open alerts
    python3 -m riverwatch doctor               # exit 1 when the server is not at rest
    python3 -m riverwatch ingest ALD-2 dump.csv

## Layout

| file | what it holds |
|---|---|
| `riverwatch/config.py` | database name, the lock class, the name prefix of our databases |
| `riverwatch/db.py` | `run`/`one` (one statement, one short session), `admin`, `Session`, `lit` |
| `riverwatch/schema.sql` | the six tables |
| `riverwatch/stations.py` | register, look up, retire; the station lock |
| `riverwatch/ingest.py` | `record_batch`, `latest`, `levels` |
| `riverwatch/alerts.py` | thresholds, `evaluate`, open alerts |
| `riverwatch/calibration.py` | re-zero a station against the staff gauge |
| `riverwatch/rollup.py` | daily minimum, maximum and mean |
| `riverwatch/health.py` | sessions, station locks and stray databases on the server |
| `riverwatch/link.py` | timing of the radio link (the modem driver lives elsewhere) |
| `riverwatch/cli.py` | the commands above |

## Data

| table | rows in production | notes |
|---|---|---|
| `stations` | 38 | never deleted, only retired |
| `readings` | about 5 million, 96 per station per day | primary key `(station_id, taken_at)` |
| `thresholds` | 31 | stations without a row never alert |
| `alerts` | a few hundred | at most one open alert per station |
| `calibrations` | about 400 | one row per crew visit |
| `daily_levels` | about 52 000 | rebuilt from `readings`, UTC days |

Levels are whole centimetres. `level_cm` is `raw_cm` plus the station's datum offset at the
time the reading was stored; a calibration corrects the newest reading only. Timestamps are
stored with time zone and reported in UTC.

## Sessions

There is no connection pool. `db.run` starts `psql` for one statement and the session ends
with it. Work that has to hold something between statements (a transaction, the station
lock) uses one `db.Session`, a `psql` kept open on a pipe, and closes it before returning.
Nothing keeps a session open between two calls, so a server at rest has no client session.

## The station lock

One writer per station. `record_batch`, `calibration.apply` and `rollup.rebuild_day` open a
transaction and take `pg_advisory_xact_lock(7411, <station id>)` before they touch the
station's rows; the lock goes with the transaction. Callers that must not queue pass
`wait=False` and get `StationBusy`.

## Health

`health.py` looks at the server, not at our tables: client sessions in `pg_stat_activity`,
station locks in `pg_locks`, and databases named `riverwatch*` other than the one in use
(old restores and forgotten test databases; the nightly dump takes every `riverwatch*`
database, so a stray one costs disk and time). `doctor` exits 1 when any of the three is
not empty.

## Tests

    python3 -m unittest discover tests

About 15 seconds. The tests need a PostgreSQL server they may create a database on, with
`PGHOST`, `PGPORT` and `PGUSER` set. The run creates the database `riverwatch_test`, loads
the schema, and drops the database when it ends, whether the tests passed or not. Every test
starts from the same three stations (`tests/support.py`).

One file: `python3 -m unittest discover tests -p test_ingest.py`. Only `python3` is
needed; there is no `python` on the gauge hosts.
