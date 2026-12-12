"""Text-message reminders for overdue loans.

Reminders go through an SMS gateway. The shed's gateway account is not live
yet, so `_deliver` only records what would have been sent.
"""
import json

from . import loans, members

GATEWAY_URL = "https://sms-gateway.invalid/v2/messages"
SENDER = "Toolshed"
TIMEOUT_SECONDS = 10

OUTBOX = []


def _deliver(request):
    """Hand one prepared request to the gateway."""
    OUTBOX.append(request)
    return {"status": "queued"}


def send_reminder(phone, text):
    request = {
        "url": GATEWAY_URL,
        "headers": {"Content-Type": "application/json"},
        "body": json.dumps({"from": SENDER, "to": phone, "text": text}),
    }
    return _deliver(request)


def remind_overdue(conn, today):
    """Text every member who has an overdue tool. Returns how many texts went out."""
    sent = 0
    for loan in loans.overdue_loans(conn, today):
        member = members.get_member(conn, loan["member_id"])
        if not member["phone"]:
            continue
        send_reminder(
            member["phone"],
            "%s was due back on %s. Please bring it to the shed." % (loan["tool_name"], loan["due_on"]),
        )
        sent += 1
    return sent
