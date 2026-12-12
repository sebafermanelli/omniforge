"""A small store used by the tests. Dates are fixed; tests pass `today` explicitly."""
import json
import os
import sys
import tempfile

sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), ".."))

TODAY = "2031-03-01"

DATA = {
    "venues": [{"id": 1, "name": "Mill Row Hall", "address": "12 Mill Row", "capacity": 60, "has_piano": True}],
    "singers": [
        {"id": 1, "name": "Imre Valdekott", "email": "imre@tallowmere.example", "voice_part": "bass", "phone": ""},
        {"id": 2, "name": "Soledad Arrenquist", "email": "soledad@tallowmere.example", "voice_part": "soprano", "phone": ""},
        {"id": 3, "name": "Bao Tranvik", "email": "bao@tallowmere.example", "voice_part": None, "phone": ""},
    ],
    "pieces": [
        {"id": 1, "title": "Evening Tide", "composer": "H. Brennholt", "status": "polishing"},
        {"id": 2, "title": "Winter Carol Set", "composer": None, "status": "new"},
    ],
    "rehearsals": [
        {"id": 1, "date": "2031-02-20", "start": "19:30", "venue_id": 1, "piece_ids": [1], "notes": "", "rsvps": {}},
        {"id": 2, "date": "2031-03-04", "start": "19:30", "venue_id": 1, "piece_ids": [1, 2], "notes": "",
         "rsvps": {"1": "yes", "2": "no"}},
    ],
}


def write_store():
    """Write DATA to a new temporary file and return its path."""
    handle = tempfile.NamedTemporaryFile("w", suffix=".json", delete=False, encoding="utf-8")
    json.dump(DATA, handle)
    handle.close()
    return handle.name
