"""Receipts are sent in the background; the provider is flaky, so calls are retried."""
import threading
import time


def call_with_retry(fn, attempts: int = 3, wait: float = 1.0):
    """Calls fn until it works, waiting longer each time. Raises the last error."""
    for attempt in range(1, attempts + 1):
        try:
            return fn()
        except Exception:
            if attempt == attempts:
                raise
            time.sleep(wait * attempt)


def send_receipt(conn, order_id: int, provider) -> threading.Thread:
    """Starts sending the receipt and returns the thread. The row says how it went."""
    conn.execute("INSERT INTO receipts (order_id, status) VALUES (?, 'sending')", (order_id,))
    conn.commit()

    def work():
        try:
            call_with_retry(lambda: provider(order_id), wait=0.01)
            status = "sent"
        except Exception:
            status = "failed"
        conn.execute("UPDATE receipts SET status = ? WHERE order_id = ?", (status, order_id))
        conn.commit()

    thread = threading.Thread(target=work)
    thread.start()
    return thread


def receipt_status(conn, order_id: int):
    row = conn.execute("SELECT status FROM receipts WHERE order_id = ?", (order_id,)).fetchone()
    return row["status"] if row else None
