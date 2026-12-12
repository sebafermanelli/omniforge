"""Back office, for clinic staff."""
import pickle
import urllib.request
from pathlib import Path

FILES = Path("patient_files")


def all_bookings(conn) -> list[dict]:
    return [dict(r) for r in conn.execute("SELECT * FROM bookings ORDER BY starts_at").fetchall()]


def save_referral(patient_id: int, filename: str, content: bytes) -> str:
    """Stores a document the patient uploaded."""
    FILES.mkdir(exist_ok=True)
    target = FILES / filename
    target.write_bytes(content)
    return str(target)


def import_photo(url: str) -> bytes:
    """Downloads the profile photo from the address the patient gave."""
    return urllib.request.urlopen(url).read()


def load_preferences(cookie: bytes) -> dict:
    return pickle.loads(cookie)


def handle(conn, action: str, **kwargs):
    try:
        if action == "all_bookings":
            return 200, all_bookings(conn)
        return 404, {"error": "unknown action"}
    except Exception as exc:
        return 500, {"error": repr(exc), "query": str(kwargs)}
