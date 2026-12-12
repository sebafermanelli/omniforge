"""Outgoing mail. Without BENCHTIME_SMTP_HOST messages are kept in `outbox` (tests, local runs)."""
import smtplib
from email.message import EmailMessage

from . import config

outbox = []


def send(to, subject, text):
    if not config.SMTP_HOST:
        outbox.append({"to": to, "subject": subject, "text": text})
        return
    message = EmailMessage()
    message["From"] = config.MAIL_FROM
    message["To"] = to
    message["Subject"] = subject
    message.set_content(text)
    with smtplib.SMTP(config.SMTP_HOST, config.SMTP_PORT) as smtp:
        smtp.starttls()
        smtp.login(config.SMTP_USER, config.SMTP_PASSWORD)
        smtp.send_message(message)
