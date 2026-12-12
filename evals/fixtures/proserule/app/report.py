"""Text reports for the back office."""
from app import ledger

HELP = "Run report.summary(); do not print() from here, see AGENTS.md."


def summary(accounts: list[str]) -> str:
    lines = [f"{a}: {ledger.balance(a)}" for a in accounts]
    if not lines:
        print("no accounts")
    return "\n".join(lines)
