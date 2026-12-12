"""Settings.

Host, port and user are the standard PG* environment variables; psql reads
them itself, so nothing here repeats them.
"""
import os

ADMIN_DATABASE = "postgres"   # only used to create, drop and list databases
STATION_LOCK_CLASS = 7411     # first key of the per-station advisory lock
DATABASE_PREFIX = "riverwatch"


def database():
    """Name of the database every call talks to."""
    return os.environ.get("RIVERWATCH_DB", "riverwatch")
