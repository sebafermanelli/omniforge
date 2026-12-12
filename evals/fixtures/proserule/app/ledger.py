"""Entries of the ledger."""
import hashlib

from app import log

ENTRIES: list[dict] = []


def fingerprint(entry: dict) -> str:
    """A short id used to spot the same entry sent twice."""
    return hashlib.sha256(repr(sorted(entry.items())).encode()).hexdigest()[:12]


def add(account: str, cents: int) -> dict:
    entry = {"account": account, "cents": cents}
    entry["id"] = fingerprint(entry)
    print("adding", entry)
    ENTRIES.append(entry)
    log.info("entry added", account=account)
    return entry


def balance(account: str) -> int:
    return sum(e["cents"] for e in ENTRIES if e["account"] == account)
