"""Settings, read once from the environment."""
import os

SERVICE_KEY = os.environ.get("SERVICE_KEY", "")
BASE_URL = os.environ.get("BASE_URL", "https://app.example.com")
