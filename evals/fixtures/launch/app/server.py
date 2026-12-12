"""Request in, response out."""
import json, logging, traceback

from app import auth

DEBUG = True
log = logging.getLogger("teamnotes")


def handle_login(conn, raw_body: str):
    log.info("login request: %s", raw_body)
    try:
        body = json.loads(raw_body)
        session = auth.login(conn, body["email"], body["password"])
        return (200, session) if session else (401, {"error": "wrong email or password"})
    except Exception as exc:
        return 500, {"error": str(exc), "trace": traceback.format_exc() if DEBUG else None}
