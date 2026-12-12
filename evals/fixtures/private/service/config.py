"""Configuration, read once from the environment."""
import os

HOST = "127.0.0.1"
PORT = int(os.environ.get("PORT", "8000"))
DATABASE_PATH = os.environ.get("DATABASE_PATH", "./data.db")
