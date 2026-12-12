"""Exports orders for the accountant."""
import csv
import io
import json
import os
from datetime import date

CSV_HEADER = ["id", "customer", "total_cents", "day"]


def _row(order: dict) -> dict:
    return {"id": order["id"], "customer": order["customer"], "total_cents": order["total_cents"], "day": order["day"].isoformat()}


def _to_csv(orders: list[dict]) -> str:
    out = io.StringIO()
    writer = csv.DictWriter(out, fieldnames=CSV_HEADER)
    writer.writeheader()
    for order in orders:
        writer.writerow(_row(order))
    return out.getvalue()


def _to_json(orders: list[dict]) -> str:
    return json.dumps([_row(order) for order in orders])


def _legacy_xml(orders: list[dict]) -> str:
    return "<orders>" + "".join(f"<order id='{o['id']}'/>" for o in orders) + "</orders>"


def export_orders(orders: list[dict], fmt: str = "json") -> str:
    """fmt is "json" or "csv"."""
    if fmt == "csv":
        return _to_csv(orders)
    if fmt == "json":
        return _to_json(orders)
    raise ValueError(f"unknown format: {fmt}")


def export_name(day: date, fmt: str = "json") -> str:
    return f"orders-{day.isoformat()}.{fmt}"
