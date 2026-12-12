"""Settings, read once from the environment."""
import os

UPLOAD_DIR = os.environ.get("UPLOAD_DIR", "./uploads")
