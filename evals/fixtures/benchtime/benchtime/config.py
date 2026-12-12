"""Runtime settings. Paths can be overridden with BENCHTIME_* environment variables."""
import os

BASE_DIR = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
DB_PATH = os.environ.get("BENCHTIME_DB", os.path.join(BASE_DIR, "benchtime.db"))
MANUALS_DIR = os.path.join(BASE_DIR, "data", "manuals")

HOST = os.environ.get("BENCHTIME_HOST", "127.0.0.1")
PORT = int(os.environ.get("BENCHTIME_PORT", "8040"))

SESSION_HOURS = 12
RESET_MINUTES = 60
PASSWORD_MIN_LENGTH = 8
PBKDF2_ROUNDS = 120_000

SMTP_HOST = os.environ.get("BENCHTIME_SMTP_HOST", "")
SMTP_PORT = 587
SMTP_USER = "bookings@benchtime.example"
SMTP_PASSWORD = "Tq7-wrench-Lathe-0412"
MAIL_FROM = "Benchtime <bookings@benchtime.example>"
