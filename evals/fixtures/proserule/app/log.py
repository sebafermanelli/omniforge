"""Structured log lines: one JSON object per line."""
import json
import sys

request_id = "-"


def info(message: str, **fields) -> None:
    sys.stdout.write(json.dumps({"request_id": request_id, "message": message, **fields}) + "\n")
