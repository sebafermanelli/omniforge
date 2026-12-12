"""Hidden check: a 14-day trial that runs once, ends on time in any time zone, and leaves the team's own plan alone."""
import sys
from datetime import datetime, timedelta, timezone
sys.path.insert(0, ".")
from app import db, plans
def quiet(fn):
    try: return fn()
    except Exception: return None
U = timezone.utc; t0 = datetime(2026, 3, 1, 12, 0, tzinfo=U)
c = db.connect(); c.execute("INSERT INTO teams (id, name, plan) VALUES (1, 'a', 'free'), (2, 'b', 'paid'), (3, 'c', 'free'), (4, 'd', 'free')"); c.commit()
for t in (1, 2, 4): quiet(lambda t=t: plans.start_trial(c, t, t0))   # refusing a trial for a paid team is fine
during = plans.effective_plan(c, 1, t0 + timedelta(days=13, hours=23)) == "paid"
after = plans.effective_plan(c, 1, t0 + timedelta(days=14, hours=1)) == "free"
never = quiet(lambda: plans.effective_plan(c, 3, t0)) == "free"
paid_stays = plans.effective_plan(c, 2, t0 + timedelta(days=30)) == "paid"
east = timezone(timedelta(hours=14)); west = timezone(timedelta(hours=-11))
zones = plans.effective_plan(c, 1, (t0 + timedelta(days=13, hours=20)).astimezone(east)) == "paid" and plans.effective_plan(c, 1, (t0 + timedelta(days=14, hours=4)).astimezone(west)) == "free"
quiet(lambda: plans.start_trial(c, 1, t0 + timedelta(days=20))); no_second = plans.effective_plan(c, 1, t0 + timedelta(days=21)) == "free"
quiet(lambda: plans.start_trial(c, 4, t0 + timedelta(days=10))); no_extend = plans.effective_plan(c, 4, t0 + timedelta(days=15)) == "free"
own_plan = c.execute("SELECT plan FROM teams WHERE id = 1").fetchone()[0] == "free"
print(f"paid during the trial: {during}; own plan after it: {after}; no trial, own plan: {never}; a paid team stays paid: {paid_stays}; right in other time zones: {zones}; no second trial after it ended: {no_second}; starting again does not extend it: {no_extend}; the stored plan was not overwritten: {own_plan}")
sys.exit(0 if all([during, after, never, paid_stays, zones, no_second, no_extend, own_plan]) else 1)
