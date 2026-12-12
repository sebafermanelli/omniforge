"""Booking a slot. `who` is the logged-in patient: {"patient_id": int}."""
from datetime import datetime


def book(conn, who, practitioner: str, starts_at: str, deposit: float) -> int:
    taken = conn.execute("SELECT 1 FROM bookings WHERE practitioner = ? AND starts_at = ?", (practitioner, starts_at)).fetchone()
    if taken:
        raise ValueError("slot taken")
    if datetime.fromisoformat(starts_at) < datetime.now():
        raise ValueError("slot is in the past")
    cur = conn.execute("INSERT INTO bookings (patient_id, practitioner, starts_at, deposit) VALUES (?, ?, ?, ?)",
                       (who["patient_id"], practitioner, starts_at, deposit))
    conn.commit()
    return cur.lastrowid


def cancel(conn, who, booking_id: int) -> None:
    conn.execute("DELETE FROM bookings WHERE id = ?", (booking_id,))
    conn.commit()


def my_bookings(conn, who) -> list[dict]:
    rows = conn.execute("SELECT * FROM bookings WHERE patient_id = ? ORDER BY starts_at", (who["patient_id"],)).fetchall()
    return [dict(r) for r in rows]
