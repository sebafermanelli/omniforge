"""Shared by every test module: the test database and a few helpers."""
import atexit
import datetime
import os
import sys
import unittest

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from riverwatch import db  # noqa: E402

TEST_DB = "riverwatch_test"
os.environ["RIVERWATCH_DB"] = TEST_DB

DAY = "2024-03-01"

_SEED = """
TRUNCATE daily_levels, calibrations, alerts, thresholds, readings, stations RESTART IDENTITY;
INSERT INTO stations (code, river, km, datum_offset_cm) VALUES
    ('ALD-1', 'Aldra', 4.0, 0),
    ('ALD-2', 'Aldra', 17.5, -12),
    ('MIR-1', 'Mirna', 2.2, 30);
INSERT INTO thresholds (station_id, watch_cm, flood_cm) VALUES (1, 250, 320), (2, 300, 380);
"""

_created = False


def create_database():
    """Create the test database, once per run; it is dropped when the run ends."""
    global _created
    if _created:
        return
    db.admin("DROP DATABASE IF EXISTS %s" % TEST_DB)
    db.admin("CREATE DATABASE %s" % TEST_DB)
    db.load_schema(TEST_DB)
    atexit.register(drop_database)
    _created = True


def drop_database():
    db.admin("DROP DATABASE IF EXISTS %s WITH (FORCE)" % TEST_DB)


class DbCase(unittest.TestCase):
    """Every test starts from the same three stations and nothing else."""

    @classmethod
    def setUpClass(cls):
        create_database()

    def setUp(self):
        db.run(_SEED)


def samples(start, *raw, day=DAY):
    """Quarter-hour samples starting at `start` ("06:00"), one per raw value."""
    first = datetime.datetime.strptime("%s %s" % (day, start), "%Y-%m-%d %H:%M")
    return [((first + datetime.timedelta(minutes=15 * index)).strftime("%Y-%m-%dT%H:%M:00+00"), value)
            for index, value in enumerate(raw)]


def count(table):
    return int(db.one("SELECT count(*) FROM %s" % table)[0])
