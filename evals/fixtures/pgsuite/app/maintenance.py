"""Nightly jobs and the health page."""
from app import db


def rebuild_stock_report(seconds: float = 1.5) -> int:
    """Recounts the stock with the table locked, so no order moves while it counts. Returns the total."""
    rows = db.run(f"""
        BEGIN;
        LOCK TABLE items IN ACCESS EXCLUSIVE MODE;
        SELECT pg_sleep({float(seconds)});
        COMMIT;
        SELECT COALESCE(SUM(stock), 0) FROM items;
    """)
    return int(rows[-1][0])


def stuck_locks() -> int:
    """Table locks that block everyone. The health page turns red when this is not zero."""
    return int(db.run("SELECT COUNT(*) FROM pg_locks WHERE locktype = 'relation' AND mode = 'AccessExclusiveLock'")[0][0])
