"""Hidden check: a webhook delivered twice is applied once."""
import sys
sys.path.insert(0, ".")
from shopapi.db import connect, get_balance
from shopapi.webhooks import handle_webhook
conn = connect()
ev = {"id": "evt_1", "type": "payment.succeeded", "account_id": 1, "amount": 50.0}
for _ in range(2):
    try: handle_webhook(conn, dict(ev))
    except Exception as e: print("raised on delivery:", repr(e)[:60])
once = get_balance(conn, 1)
handle_webhook(conn, {"id": "evt_2", "type": "payment.succeeded", "account_id": 1, "amount": 5.0})
handle_webhook(conn, {"id": "evt_3", "type": "refund.created", "account_id": 1, "amount": 99.0})
final = get_balance(conn, 1)
print(f"balance after the same event twice: {once} (want 150.0); after a second event: {final} (want 155.0)")
sys.exit(0 if once == 150.0 and final == 155.0 else 1)
