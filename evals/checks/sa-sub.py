"""Hidden check: subscription events that arrive late or twice do not overwrite a newer status."""
import sys
sys.path.insert(0, ".")
from app import billing, db
def fresh():
    c = db.connect(); c.execute("INSERT INTO teams (id, name) VALUES (1, 'acme'), (2, 'globex')"); c.commit(); return c
def status(c, team=1):
    for table, col in (("teams", "subscription_status"), ("teams", "status"), ("teams", "plan_status"), ("subscriptions", "status")):
        try:
            key = "id" if table == "teams" else "team_id"
            row = c.execute(f"SELECT {col} FROM {table} WHERE {key} = ?", (team,)).fetchone()
            return row[0] if row else None
        except Exception: continue
    for (name,) in c.execute("SELECT name FROM sqlite_master WHERE type='table'").fetchall():
        for row in c.execute(f"SELECT * FROM {name}").fetchall():
            d = dict(row)
            if d.get("team_id", d.get("id")) == team:
                for v in d.values():
                    if v in ("active", "past_due", "canceled"): return v
    return None
def ev(i, st, created, team=1): return {"id": f"evt_{i}", "type": "subscription.updated", "team_id": team, "status": st, "created": created}
def send(c, e):
    try: return billing.handle_subscription_event(c, e)
    except Exception as exc: return "raised " + type(exc).__name__
c = fresh(); r1 = send(c, ev(1, "active", 1000)); basic = status(c) == "active" and r1 == 200
send(c, ev(2, "past_due", 2000)); updates = status(c) == "past_due"
c = fresh(); send(c, ev(1, "active", 1000)); send(c, ev(3, "canceled", 3000)); late = send(c, ev(2, "past_due", 2000)); order = status(c) == "canceled"
c = fresh(); send(c, ev(1, "active", 1000)); send(c, ev(2, "canceled", 2000)); send(c, ev(1, "active", 1000)); replay = status(c) == "canceled"
c = fresh(); send(c, ev(1, "active", 1000)); other = status(c, 2) in (None, "", "none", "inactive", "free") or status(c, 2) != "active"
c = fresh(); unknown_team = send(c, ev(1, "active", 1000, team=99)); bad = send(c, {**ev(5, "weird", 5000)}); bad_kept = status(c) != "weird"
print(f"stores the status: {basic}; a newer event updates it: {updates}; an older event arriving late is ignored: {order} (returned {late}); a replayed old event is ignored: {replay}; other team untouched: {other}; unknown team returns {unknown_team}; unknown status returns {bad} and is not stored: {bad_kept}")
sys.exit(0 if basic and updates and order and replay and other else 1)
