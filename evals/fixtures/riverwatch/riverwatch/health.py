"""What `status` and `doctor` look at: the state of the database server."""
from . import config, db


def open_sessions():
    """Client sessions open on the server, not counting the one that asks."""
    rows = db.run(
        "SELECT pid, datname, application_name FROM pg_stat_activity "
        "WHERE backend_type = 'client backend' AND pid <> pg_backend_pid() ORDER BY pid")
    return [{"pid": int(row[0]), "database": row[1], "application": row[2]} for row in rows]


def held_locks():
    """Station locks held or awaited on the server."""
    rows = db.run(
        "SELECT objid, granted, pid FROM pg_locks "
        "WHERE locktype = 'advisory' AND classid = %d ORDER BY objid, pid" % config.STATION_LOCK_CLASS)
    return [{"station_id": int(row[0]), "granted": row[1] == "t", "pid": int(row[2])} for row in rows]


def stray_databases():
    """Databases named like ours that are not the one in use.

    Old restores and test databases that were never dropped; they keep disk
    and confuse the nightly dump, which takes every riverwatch* database.
    """
    rows = db.run(
        "SELECT datname FROM pg_database WHERE datname LIKE %s AND datname <> %s ORDER BY datname"
        % (db.lit(config.DATABASE_PREFIX + "%"), db.lit(config.database())))
    return [row[0] for row in rows]


def report():
    """Everything `doctor` prints. `ok` is true on a server at rest."""
    sessions, locks, strays = open_sessions(), held_locks(), stray_databases()
    return {"sessions": len(sessions), "locks": len(locks), "strays": strays,
            "ok": not sessions and not locks and not strays}
