"""User accounts, stored in users.json."""
import json
from pathlib import Path

USERS = Path(__file__).resolve().parent.parent / "users.json"


def load_users():
    return json.loads(USERS.read_text(encoding="utf-8"))
