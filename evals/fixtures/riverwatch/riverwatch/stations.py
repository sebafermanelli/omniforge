"""The stations of the network."""
import re

from . import config, db

_CODE = re.compile(r"^[A-Z]{3}-[1-9][0-9]?$")
_COLUMNS = "id, code, river, km, datum_offset_cm, retired_at"


class UnknownStation(LookupError):
    pass


class StationBusy(RuntimeError):
    """Another writer holds the station lock."""


def _station(row):
    return {"id": int(row[0]), "code": row[1], "river": row[2], "km": float(row[3]),
            "offset_cm": int(row[4]), "retired": row[5] != ""}


def register(code, river, km):
    if not _CODE.match(code):
        raise ValueError("station codes look like ALD-2")
    if db.one("SELECT 1 FROM stations WHERE code = %s" % db.lit(code)):
        raise ValueError("station %s already exists" % code)
    row = db.one("INSERT INTO stations (code, river, km) VALUES (%s, %s, %s) RETURNING id"
                 % (db.lit(code), db.lit(river), db.lit(km)))
    return int(row[0])


def get(code):
    row = db.one("SELECT %s FROM stations WHERE code = %s" % (_COLUMNS, db.lit(code)))
    if row is None:
        raise UnknownStation(code)
    return _station(row)


def active():
    """Stations in service, upstream last."""
    rows = db.run("SELECT %s FROM stations WHERE retired_at IS NULL ORDER BY river, km" % _COLUMNS)
    return [_station(row) for row in rows]


def retire(code):
    station = get(code)
    if station["retired"]:
        raise ValueError("station %s is already retired" % code)
    db.run("UPDATE stations SET retired_at = now() WHERE id = %d" % station["id"])


def lock(session, station_id, wait=True):
    """Take the station lock inside the transaction open on `session`.

    One writer per station: every write path takes this lock first and keeps
    it until its transaction ends.
    """
    if wait:
        session.query("SELECT pg_advisory_xact_lock(%d, %d)" % (config.STATION_LOCK_CLASS, station_id))
        return
    got = session.query("SELECT pg_try_advisory_xact_lock(%d, %d)" % (config.STATION_LOCK_CLASS, station_id))
    if got[0][0] != "t":
        raise StationBusy("station %d is being written by someone else" % station_id)
