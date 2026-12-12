"""Talking to PostgreSQL through psql (there is no driver on the gauge hosts)."""
import os
import subprocess

from . import config

SEP = "\x1f"
_PSQL = ["psql", "-X", "-q", "-At", "-F", SEP]
_DONE = "--riverwatch-done--"
SCHEMA_FILE = os.path.join(os.path.dirname(os.path.abspath(__file__)), "schema.sql")


class DbError(Exception):
    pass


def lit(value):
    """SQL literal for a Python value."""
    if value is None:
        return "NULL"
    if isinstance(value, bool):
        return "true" if value else "false"
    if isinstance(value, (int, float)):
        return repr(value)
    return "'" + str(value).replace("'", "''") + "'"


def _rows(text):
    return [line.split(SEP) for line in text.split("\n") if line != ""]


def run(sql, database=None):
    """One statement in its own short session. Returns the rows as lists of strings."""
    proc = subprocess.run(
        _PSQL + ["-v", "ON_ERROR_STOP=1", "-d", database or config.database(), "-c", sql],
        capture_output=True, text=True)
    if proc.returncode != 0:
        raise DbError(proc.stderr.strip() or "psql exited with %d" % proc.returncode)
    return _rows(proc.stdout)


def one(sql, database=None):
    rows = run(sql, database)
    return rows[0] if rows else None


def admin(sql):
    """A statement on the maintenance database (CREATE DATABASE and friends)."""
    return run(sql, config.ADMIN_DATABASE)


def load_schema(database=None):
    proc = subprocess.run(
        _PSQL + ["-v", "ON_ERROR_STOP=1", "-d", database or config.database(), "-f", SCHEMA_FILE],
        capture_output=True, text=True)
    if proc.returncode != 0:
        raise DbError(proc.stderr.strip())


class Session:
    """A session that stays open, for work that spans several statements.

    Needed whenever something must be held between statements: a transaction,
    the station lock. Always close it (or use it in a `with` block).
    """

    def __init__(self, database=None):
        self._proc = subprocess.Popen(
            _PSQL + ["-d", database or config.database()],
            stdin=subprocess.PIPE, stdout=subprocess.PIPE, stderr=subprocess.DEVNULL, text=True)

    def query(self, sql):
        self._proc.stdin.write(sql.rstrip().rstrip(";") + ";\n")
        self._proc.stdin.write("\\echo %s :SQLSTATE :LAST_ERROR_MESSAGE\n" % _DONE)
        self._proc.stdin.flush()
        rows = []
        for line in self._proc.stdout:
            line = line.rstrip("\n")
            if line.startswith(_DONE):
                state, _, message = line[len(_DONE) + 1:].partition(" ")
                if state != "00000":
                    raise DbError(message or state)
                return rows
            if line != "":
                rows.append(line.split(SEP))
        raise DbError("the session ended unexpectedly")

    def close(self):
        if self._proc.poll() is None:
            try:
                self._proc.stdin.write("\\q\n")
                self._proc.stdin.close()
            except OSError:
                pass
            self._proc.wait()
        self._proc.stdout.close()

    def __enter__(self):
        return self

    def __exit__(self, *exc):
        self.close()
        return False
