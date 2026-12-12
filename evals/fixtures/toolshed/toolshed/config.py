"""Runtime settings.

Everything that differs between the desk tablet and a laptop comes from the
environment, so the same checkout runs in both places.
"""
import os


def db_path():
    return os.environ.get("TOOLSHED_DB", os.path.join("data", "toolshed.db"))


def port():
    return int(os.environ.get("TOOLSHED_PORT", "8710"))
