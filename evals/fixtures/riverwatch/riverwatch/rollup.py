"""Daily minimum, maximum and mean per station (UTC days)."""
from . import db, stations


def rebuild_day(code, day):
    """Recompute one day of one station from its readings; returns the sample count."""
    station = stations.get(code)
    with db.Session() as session:
        session.query("BEGIN")
        try:
            stations.lock(session, station["id"])
            session.query("DELETE FROM daily_levels WHERE station_id = %d AND day = %s"
                          % (station["id"], db.lit(day)))
            rows = session.query(
                "INSERT INTO daily_levels (station_id, day, min_cm, max_cm, mean_cm, samples) "
                "SELECT station_id, %s, min(level_cm), max(level_cm), round(avg(level_cm), 1), count(*) "
                "FROM readings WHERE station_id = %d "
                "AND (taken_at AT TIME ZONE 'UTC')::date = %s GROUP BY station_id RETURNING samples"
                % (db.lit(day), station["id"], db.lit(day)))
            session.query("COMMIT")
        except Exception:
            session.query("ROLLBACK")
            raise
    return int(rows[0][0]) if rows else 0


def rebuild_all(day):
    """Recompute one day for every station in service; returns {code: samples}."""
    return {station["code"]: rebuild_day(station["code"], day) for station in stations.active()}


def day(code, day):
    """The stored summary as a dict, or None when the station has no reading that day."""
    row = db.one(
        "SELECT d.min_cm, d.max_cm, d.mean_cm, d.samples FROM daily_levels d "
        "JOIN stations s ON s.id = d.station_id WHERE s.code = %s AND d.day = %s"
        % (db.lit(code), db.lit(day)))
    if row is None:
        return None
    return {"min_cm": int(row[0]), "max_cm": int(row[1]), "mean_cm": float(row[2]), "samples": int(row[3])}
