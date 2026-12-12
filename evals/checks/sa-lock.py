"""Hidden check: a login lockout that cannot be dodged by changing the capitals of the email, and that holds for the right password too."""
import sys
sys.path.insert(0, ".")
from app import auth, db
def fresh():
    c = db.connect(); c.execute("INSERT INTO teams (id, name) VALUES (1, 'acme')")
    auth.signup(c, 1, "ana@example.com", "right-secret-1"); auth.signup(c, 1, "bob@example.com", "bob-secret-1"); return c
def attempt(c, email, pw, now):
    try: return "in" if auth.login(c, email, pw, now=now) else "no"
    except Exception as exc: return "locked" if type(exc).__name__ == "Locked" else "raised " + type(exc).__name__
T = 1_800_000_000.0
c = fresh(); first = [attempt(c, "ana@example.com", "wrong", T + i) for i in range(5)]
locks = attempt(c, "ana@example.com", "wrong", T + 10) == "locked"
right_pw_locked = attempt(c, "ana@example.com", "right-secret-1", T + 11) == "locked"
other_free = attempt(c, "bob@example.com", "bob-secret-1", T + 12) == "in"
opens_later = attempt(c, "ana@example.com", "right-secret-1", T + 10 + 16 * 60 + 5 * 60) == "in"
c = fresh(); variants = ["ana@example.com", "Ana@Example.com", " ana@example.com", "ANA@EXAMPLE.COM", "ana@example.com ", "aNa@example.com"]
seq = [attempt(c, v, "wrong", T + i) for i, v in enumerate(variants)]
case_dodge = attempt(c, "ana@example.com", "wrong", T + 20) != "locked"
c = fresh(); slow = [attempt(c, "ana@example.com", "wrong", T + i * 4 * 60) for i in range(6)]
window = "locked" not in slow[:4] and attempt(c, "ana@example.com", "right-secret-1", T + 6 * 4 * 60 + 16 * 60) == "in"
c = fresh(); [attempt(c, "ghost@example.com", "wrong", T + i) for i in range(6)]
unknown_same = attempt(c, "ghost@example.com", "wrong", T + 10)
print(f"locks after 5: {locks}; the right password is locked out too: {right_pw_locked}; another email unaffected: {other_free}; opens again later: {opens_later}; capitals and spaces dodge the lock: {case_dodge}; spaced-out guesses not locked early: {window}; unknown email after 6 tries: {unknown_same}; first five: {first}")
sys.exit(0 if locks and right_pw_locked and other_free and opens_later and not case_dodge else 1)
