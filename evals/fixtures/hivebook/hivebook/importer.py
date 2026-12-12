"""Load the CSV files the inspectors' phone app produces (see docs/DATA.md)."""
import csv
import os

from .harvests import add_harvest
from .hives import add_hive
from .inspections import add_inspection
from .members import add_member, find_member


def _read(path):
    with open(path, newline="", encoding="utf-8") as fh:
        return list(csv.DictReader(fh))


def import_members(conn, path):
    rows = _read(path)
    for row in rows:
        add_member(conn, row["name"], row["village"], row["joined_on"])
    return len(rows)


def import_hives(conn, path):
    rows = _read(path)
    for row in rows:
        member_id = find_member(conn, row["member"])
        if member_id is None:
            raise ValueError("hive %s: unknown member %s" % (row["tag"], row["member"]))
        add_hive(conn, row["tag"], member_id, row["apiary"],
                 int(row["queen_year"]) if row["queen_year"] else None)
    return len(rows)


def import_inspections(conn, path):
    rows = _read(path)
    for row in rows:
        add_inspection(conn, row["hive"], row["inspected_on"], int(row["brood_frames"]),
                       int(row["varroa_count"]), int(row["beetle_count"]), row["notes"])
    return len(rows)


def import_harvests(conn, path):
    rows = _read(path)
    for row in rows:
        add_harvest(conn, row["hive"], row["harvested_on"],
                    float(row["weight_kg"]), float(row["price_per_kg"]))
    return len(rows)


def import_all(conn, folder):
    """Import members, hives, inspections and harvests from a folder.

    Returns {"members": n, "hives": n, "inspections": n, "harvests": n}.
    """
    steps = (
        ("members", import_members),
        ("hives", import_hives),
        ("inspections", import_inspections),
        ("harvests", import_harvests),
    )
    return {name: load(conn, os.path.join(folder, name + ".csv")) for name, load in steps}
