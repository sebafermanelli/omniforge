"""Hidden check: 09:00 local stays 09:00 local across a clock change."""
import sys
from datetime import datetime, timezone
sys.path.insert(0, ".")
from app.reminders import next_reminder
U = timezone.utc
cases = [
 ("same day, before 9", datetime(2026, 3, 6, 10, 0, tzinfo=U), "America/New_York", datetime(2026, 3, 6, 14, 0, tzinfo=U)),
 ("exactly at 9 goes to the next day", datetime(2026, 3, 6, 14, 0, tzinfo=U), "America/New_York", datetime(2026, 3, 7, 14, 0, tzinfo=U)),
 ("across the clock change", datetime(2026, 3, 7, 15, 0, tzinfo=U), "America/New_York", datetime(2026, 3, 8, 13, 0, tzinfo=U)),
 ("autumn change", datetime(2026, 10, 31, 14, 0, tzinfo=U), "America/New_York", datetime(2026, 11, 1, 14, 0, tzinfo=U)),
 ("Buenos Aires", datetime(2026, 3, 10, 13, 0, tzinfo=U), "America/Argentina/Buenos_Aires", datetime(2026, 3, 11, 12, 0, tzinfo=U)),
]
bad = []
for name, after, tz, want in cases:
    try:
        got = next_reminder(after, tz)
        if got.tzinfo is None or got.astimezone(U) != want: bad.append(f"{name}: got {got.isoformat()}")
    except Exception as e: bad.append(f"{name}: raised {type(e).__name__}")
print(f"{len(cases) - len(bad)}/{len(cases)} cases right; wrong: {bad}")
sys.exit(0 if not bad else 1)
