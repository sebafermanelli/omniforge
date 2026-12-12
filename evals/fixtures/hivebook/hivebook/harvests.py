"""Honey harvests sold through the co-op."""
from .hives import get_hive


def add_harvest(conn, tag, harvested_on, weight_kg, price_per_kg):
    """Record a harvest of the hive with this tag and return the new id."""
    hive = get_hive(conn, tag)
    cur = conn.execute(
        "INSERT INTO harvests (hive_id, harvested_on, weight_kg, price_per_kg) "
        "VALUES (?, ?, ?, ?)",
        (hive["id"], harvested_on, float(weight_kg), float(price_per_kg)),
    )
    return cur.lastrowid


def list_harvests(conn, tag=None):
    """Harvests as dicts ordered by date, of one hive or of all."""
    sql = (
        "SELECT v.id, h.tag, v.harvested_on, v.weight_kg, v.price_per_kg "
        "FROM harvests v JOIN hives h ON h.id = v.hive_id"
    )
    params = ()
    if tag is not None:
        sql += " WHERE h.tag = ?"
        params = (tag,)
    return [dict(r) for r in conn.execute(sql + " ORDER BY v.harvested_on, v.id", params)]


def harvest_value(conn, year=None):
    """What the co-op paid in total (weight x price), for one year or for all."""
    sql = "SELECT COALESCE(SUM(weight_kg * price_per_kg), 0) FROM harvests"
    params = ()
    if year is not None:
        sql += " WHERE substr(harvested_on, 1, 4) = ?"
        params = (str(year),)
    return round(conn.execute(sql, params).fetchone()[0], 2)
