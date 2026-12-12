"""Customer attachments."""
from pathlib import Path

UPLOADS = Path(__file__).resolve().parent.parent / "uploads"


def list_attachments():
    return sorted(p.name for p in UPLOADS.iterdir() if p.is_file())
