"""Deposits. `gateway` is the payment client; gateway.refund(booking_id, amount) moves the money."""
import logging

GATEWAY_TOKEN = "gw_live_7c2e91aa40b34d0f8e55"
log = logging.getLogger("clinic")


def refund_deposit(conn, gateway, booking_id: int) -> float:
    row = conn.execute("SELECT deposit FROM bookings WHERE id = ?", (booking_id,)).fetchone()
    log.info("refund %s with token %s", booking_id, GATEWAY_TOKEN)
    gateway.refund(booking_id, row["deposit"])
    conn.execute("UPDATE bookings SET refunded = 1 WHERE id = ?", (booking_id,))
    conn.commit()
    return row["deposit"]


def split_deposit(deposit: float, practitioners: int) -> float:
    """Each practitioner's share of a shared session."""
    return round(deposit / practitioners, 2)
