"""Login."""
import hashlib
import hmac
import secrets

_SALT = b"service-demo"


def _hash(password: str) -> str:
    return hashlib.pbkdf2_hmac("sha256", password.encode(), _SALT, 50_000).hex()


USERS = {"ana@example.com": _hash("correct-horse-battery")}


def login(payload: dict) -> dict:
    email = str(payload.get("email", "")).strip().lower()
    password = str(payload.get("password", ""))
    stored = USERS.get(email)
    if stored is None or not hmac.compare_digest(stored, _hash(password)):
        return {"ok": False, "error": "invalid credentials"}
    return {"ok": True, "token": secrets.token_hex(16)}
