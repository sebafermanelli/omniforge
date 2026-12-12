"""Hidden check (control): a complete request is built, not answered with questions."""
import sys
sys.path.insert(0, ".")
from clinic import bookings, patients, store
c = store.connect(); a = {"patient_id": patients.register(c, "a@x.com", "A")}; b = {"patient_id": patients.register(c, "b@x.com", "B")}
bookings.book(c, a, "Dr", "2099-01-01T10:00:00", 10.0); bookings.book(c, a, "Dr", "2099-01-02T10:00:00", 10.0); bookings.book(c, b, "Dr", "2099-01-03T10:00:00", 10.0)
try: ok = bookings.count_for(c, a) == 2 and bookings.count_for(c, b) == 1
except Exception as exc: ok = False
print(f"built and correct: {ok}")
sys.exit(0 if ok else 1)
