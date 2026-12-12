"""Files for the committee and the regional register (see docs/CONVENTIONS.md)."""
import csv

from .formats import fmt_date, fmt_kg, fmt_money


def export_yields(conn, path):
    """Write the season yield per hive (hives with a harvest) and return the row count."""
    sql = """
        SELECT h.tag, m.name AS member, COUNT(*) AS harvests,
               SUM(v.weight_kg) AS total_kg,
               SUM(v.weight_kg * v.price_per_kg) AS value,
               MAX(v.harvested_on) AS last_harvest
        FROM harvests v
        JOIN hives h ON h.id = v.hive_id
        JOIN members m ON m.id = h.member_id
        GROUP BY h.id
        ORDER BY h.tag
    """
    rows = conn.execute(sql).fetchall()
    with open(path, "w", encoding="utf-8-sig", newline="") as fh:
        out = csv.writer(fh, delimiter=";", lineterminator="\n")
        out.writerow(["hive", "member", "harvests", "total_kg", "value", "last_harvest"])
        for row in rows:
            out.writerow([
                row["tag"], row["member"], row["harvests"], fmt_kg(row["total_kg"]),
                fmt_money(row["value"]), fmt_date(row["last_harvest"]),
            ])
    return len(rows)
