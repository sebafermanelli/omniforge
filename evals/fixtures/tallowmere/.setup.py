"""Create data/store.json with sample data (the file is git-ignored).

Run from the repository root: python3 .setup.py
"""
import json
import os
from datetime import date, timedelta

ROOT = os.getcwd()
TODAY = date.today()


def day(offset):
    return (TODAY + timedelta(days=offset)).isoformat()


SINGERS = [
    ("Imre Valdekott", "bass"), ("Soledad Arrenquist", "soprano"), ("Bao Tranvik", "tenor"),
    ("Odile Marchetta-Rao", "alto"), ("Kwabena Estlund", "bass"), ("Petra Holloway-Sze", "soprano"),
    ("Tamsin Okonjoya", "alto"), ("Leif Carmichal", "tenor"), ("Nour Abendroth", "soprano"),
    ("Ruairi Venkatesan", None),
]

STORE = {
    "venues": [
        {"id": 1, "name": "Mill Row Hall", "address": "12 Mill Row", "capacity": 60, "has_piano": True},
        {"id": 2, "name": "Old Customs House, upper room", "address": "3 Quay Steps", "capacity": 35, "has_piano": False},
        {"id": 3, "name": "Fenwater Chapel", "address": "Chapel Lane", "capacity": 120, "has_piano": True},
    ],
    "singers": [
        {"id": i + 1, "name": name, "email": name.split()[0].lower() + "@tallowmere.example",
         "voice_part": part, "phone": ""}
        for i, (name, part) in enumerate(SINGERS)
    ],
    "pieces": [
        {"id": 1, "title": "Evening Tide", "composer": "H. Brennholt", "status": "polishing"},
        {"id": 2, "title": "Lanterns on the Water", "composer": "O. Marchetta-Rao", "status": "learning"},
        {"id": 3, "title": "The Ferryman's Round", "composer": "", "status": "ready"},
        {"id": 4, "title": "Sanctus in D", "composer": "J. Aldermoor", "status": "learning"},
        {"id": 5, "title": "Winter Carol Set", "composer": None, "status": "new"},
    ],
    "rehearsals": [
        {"id": 1, "date": day(-7), "start": "19:30", "venue_id": 1, "piece_ids": [1, 3], "notes": "",
         "rsvps": {"1": "yes", "2": "yes", "3": "no"}},
        {"id": 2, "date": day(3), "start": "19:30", "venue_id": 1, "piece_ids": [1, 2, 4],
         "notes": "Basses: bring the marked-up copies of the Sanctus.",
         "rsvps": {"1": "yes", "2": "yes", "4": "yes", "5": "no", "7": "yes"}},
        {"id": 3, "date": day(10), "start": "19:00", "venue_id": 2, "piece_ids": [2, 4, 5], "notes": "", "rsvps": {}},
        {"id": 4, "date": day(17), "start": "19:30", "venue_id": 3, "piece_ids": [1, 2, 3, 4], "notes": "", "rsvps": {}},
    ],
}

path = os.path.join(ROOT, "data", "store.json")
os.makedirs(os.path.dirname(path), exist_ok=True)
with open(path, "w", encoding="utf-8") as handle:
    json.dump(STORE, handle, indent=2)
print("wrote", path)
