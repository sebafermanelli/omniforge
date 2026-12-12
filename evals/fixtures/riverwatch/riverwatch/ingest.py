"""Storing the batches the loggers send."""
from . import alerts, db, link, stations


def record_batch(code, samples, wait=True):
    """Store a batch of (timestamp, raw_cm) samples; returns how many were new.

    Samples already stored (the logger resends until acknowledged) are ignored.
    With wait=False a busy station raises StationBusy instead of queueing.
    """
    station = stations.get(code)
    if station["retired"]:
        raise ValueError("station %s is retired" % code)
    if not samples:
        return 0
    values = ", ".join(
        "(%d, %s, %d, %d)" % (station["id"], db.lit(taken_at), raw, raw + station["offset_cm"])
        for taken_at, raw in samples)
    with db.Session() as session:
        session.query("BEGIN")
        try:
            stations.lock(session, station["id"], wait)
            new = session.query(
                "INSERT INTO readings (station_id, taken_at, raw_cm, level_cm) VALUES %s "
                "ON CONFLICT DO NOTHING RETURNING 1" % values)
            link.acknowledge(code, len(samples))
            session.query("COMMIT")
        except Exception:
            session.query("ROLLBACK")
            raise
    alerts.evaluate(code)
    return len(new)


def latest(code):
    """The newest reading of a station as (timestamp, level_cm), or None."""
    row = db.one(
        "SELECT to_char(r.taken_at AT TIME ZONE 'UTC', 'YYYY-MM-DD\"T\"HH24:MI'), r.level_cm "
        "FROM readings r JOIN stations s ON s.id = r.station_id "
        "WHERE s.code = %s ORDER BY r.taken_at DESC LIMIT 1" % db.lit(code))
    return (row[0], int(row[1])) if row else None


def levels(code, since, until):
    """Levels of a station in [since, until), oldest first."""
    rows = db.run(
        "SELECT r.level_cm FROM readings r JOIN stations s ON s.id = r.station_id "
        "WHERE s.code = %s AND r.taken_at >= %s AND r.taken_at < %s ORDER BY r.taken_at"
        % (db.lit(code), db.lit(since), db.lit(until)))
    return [int(row[0]) for row in rows]
