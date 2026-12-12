import json
from pathlib import Path

from crm.models import from_row

DATA = Path(__file__).resolve().parent.parent / "data" / "orders.json"


def load_orders():
    return [from_row(row) for row in json.loads(DATA.read_text(encoding="utf-8"))]
