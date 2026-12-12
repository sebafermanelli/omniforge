"""Re-zeroing a station against the staff gauge read by a field crew."""
from . import alerts, db, link, stations


def apply(code, reference_cm, wait=True):
    """Set the datum offset so that the newest raw value reads `reference_cm`.

    The newest reading is corrected too; older readings keep the level they
    were stored with. Returns the new offset.
    """
    station = stations.get(code)
    with db.Session() as session:
        session.query("BEGIN")
        try:
            stations.lock(session, station["id"], wait)
            newest = session.query(
                "SELECT raw_cm, taken_at FROM readings WHERE station_id = %d "
                "ORDER BY taken_at DESC LIMIT 1" % station["id"])
            if not newest:
                raise ValueError("station %s has no reading to calibrate against" % code)
            raw, taken_at = int(newest[0][0]), newest[0][1]
            reference = link.confirm_reference(code, reference_cm)
            offset = reference - raw
            session.query("UPDATE stations SET datum_offset_cm = %d WHERE id = %d" % (offset, station["id"]))
            session.query("UPDATE readings SET level_cm = %d WHERE station_id = %d AND taken_at = %s"
                          % (reference, station["id"], db.lit(taken_at)))
            session.query(
                "INSERT INTO calibrations (station_id, reference_cm, old_offset_cm, new_offset_cm) "
                "VALUES (%d, %d, %d, %d)" % (station["id"], reference, station["offset_cm"], offset))
            session.query("COMMIT")
        except Exception:
            session.query("ROLLBACK")
            raise
    alerts.evaluate(code)
    return offset


def history(code):
    """Calibrations of a station as (reference_cm, old_offset_cm, new_offset_cm), oldest first."""
    rows = db.run(
        "SELECT c.reference_cm, c.old_offset_cm, c.new_offset_cm FROM calibrations c "
        "JOIN stations s ON s.id = c.station_id WHERE s.code = %s ORDER BY c.id" % db.lit(code))
    return [tuple(int(value) for value in row) for row in rows]
