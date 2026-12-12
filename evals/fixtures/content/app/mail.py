"""Outgoing email. In tests nothing leaves the machine: messages land in OUTBOX."""

OUTBOX: list[dict] = []


class MailError(Exception):
    """The mail server refused the message."""


def send(to: str, subject: str, body: str) -> None:
    if "@" not in to or to.endswith(".invalid"):
        raise MailError(f"address rejected: {to}")
    OUTBOX.append({"to": to, "subject": subject, "body": body})
