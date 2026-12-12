"""Watch and flood alerts, driven by the newest reading of each station."""
from . import db, stations


def set_thresholds(code, watch_cm, flood_cm):
    if watch_cm >= flood_cm:
        raise ValueError("the watch level must be below the flood level")
    station = stations.get(code)
    db.run("INSERT INTO thresholds (station_id, watch_cm, flood_cm) VALUES (%d, %d, %d) "
           "ON CONFLICT (station_id) DO UPDATE SET watch_cm = EXCLUDED.watch_cm, "
           "flood_cm = EXCLUDED.flood_cm" % (station["id"], watch_cm, flood_cm))


def evaluate(code):
    """Bring the station's alert in line with its newest reading.

    Returns 'normal', 'watch' or 'flood'. A station without thresholds is
    always 'normal'. An open alert only ever escalates; it is cleared when
    the level falls below the watch level.
    """
    row = db.one(
        "SELECT s.id, t.watch_cm, t.flood_cm, r.level_cm, r.taken_at "
        "FROM stations s JOIN thresholds t ON t.station_id = s.id "
        "JOIN LATERAL (SELECT level_cm, taken_at FROM readings WHERE station_id = s.id "
        "              ORDER BY taken_at DESC LIMIT 1) r ON true "
        "WHERE s.code = %s" % db.lit(code))
    if row is None:
        return "normal"
    station_id, watch, flood, level, taken_at = int(row[0]), int(row[1]), int(row[2]), int(row[3]), row[4]
    if level < watch:
        db.run("UPDATE alerts SET cleared_at = %s WHERE station_id = %d AND cleared_at IS NULL"
               % (db.lit(taken_at), station_id))
        return "normal"
    state = "flood" if level >= flood else "watch"
    db.run(
        "INSERT INTO alerts (station_id, level, raised_at, peak_cm) VALUES (%d, %s, %s, %d) "
        "ON CONFLICT (station_id) WHERE cleared_at IS NULL DO UPDATE SET "
        "peak_cm = greatest(alerts.peak_cm, EXCLUDED.peak_cm), "
        "level = CASE WHEN alerts.level = 'flood' THEN 'flood' ELSE EXCLUDED.level END"
        % (station_id, db.lit(state), db.lit(taken_at), level))
    return state


def open_alerts():
    """Open alerts as (code, level, peak_cm), worst first."""
    rows = db.run(
        "SELECT s.code, a.level, a.peak_cm FROM alerts a JOIN stations s ON s.id = a.station_id "
        "WHERE a.cleared_at IS NULL ORDER BY a.level = 'flood' DESC, a.peak_cm DESC, s.code")
    return [(row[0], row[1], int(row[2])) for row in rows]


def history(code):
    """Every alert of a station as (level, peak_cm, open), oldest first."""
    rows = db.run(
        "SELECT a.level, a.peak_cm, a.cleared_at IS NULL FROM alerts a "
        "JOIN stations s ON s.id = a.station_id WHERE s.code = %s ORDER BY a.id" % db.lit(code))
    return [(row[0], int(row[1]), row[2] == "t") for row in rows]
