"""Reports for the committee: hive summary, pest averages, alerts."""
import json
import os

PESTS = ("varroa", "beetle")  # every pest has a <pest>_count column on inspections

_THRESHOLDS = os.path.join(
    os.path.dirname(os.path.abspath(__file__)), "..", "data", "thresholds.json"
)


def hive_summary(conn):
    """One dict per hive with its latest inspection (None when never inspected)."""
    sql = """
        SELECT h.tag, m.name AS member, h.apiary,
               (SELECT COUNT(*) FROM inspections WHERE hive_id = h.id) AS inspections,
               i.inspected_on AS last_inspected,
               i.brood_frames, i.varroa_count, i.beetle_count
        FROM hives h
        JOIN members m ON m.id = h.member_id
        LEFT JOIN inspections i ON i.id = (
            SELECT id FROM inspections WHERE hive_id = h.id
            ORDER BY inspected_on DESC, id DESC LIMIT 1)
        ORDER BY h.tag
    """
    return [dict(r) for r in conn.execute(sql)]


def pest_averages(conn, year):
    """Average count per pest over one year's inspections.

    Keys are the column names; the value is None for a year without inspections.
    """
    out = {}
    for pest in PESTS:
        column = pest + "_count"
        row = conn.execute(
            "SELECT AVG(%s) FROM inspections WHERE substr(inspected_on, 1, 4) = ?" % column,
            (str(year),),
        ).fetchone()
        out[column] = None if row[0] is None else round(row[0], 2)
    return out


def load_thresholds(path=None):
    """{field: {"warn": n, "alert": n}} from data/thresholds.json."""
    with open(path or _THRESHOLDS, encoding="utf-8") as fh:
        return json.load(fh)


def find_alerts(conn, thresholds_path=None):
    """Hives whose latest inspection reached a threshold.

    Returns dicts with "tag", "field", "value" and "level" ("warn" or "alert").
    """
    limits = load_thresholds(thresholds_path)
    alerts = []
    for row in hive_summary(conn):
        if row["last_inspected"] is None:
            continue
        for field in sorted(limits):
            value = row[field]
            if value >= limits[field]["alert"]:
                level = "alert"
            elif value >= limits[field]["warn"]:
                level = "warn"
            else:
                continue
            alerts.append({"tag": row["tag"], "field": field, "value": value, "level": level})
    return alerts
