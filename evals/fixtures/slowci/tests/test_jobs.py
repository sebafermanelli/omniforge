import time

from app import jobs, orders
from tests.base import DbTest

LINES = [{"sku": "tea", "qty": 1, "price_cents": 450}]


class Flaky:
    def __init__(self, failures):
        self.failures, self.calls = failures, 0

    def __call__(self, *args):
        self.calls += 1
        if self.calls <= self.failures:
            raise ConnectionError("provider down")
        return "ok"


class RetryTest(DbTest):
    def test_returns_when_it_works(self):
        self.assertEqual(jobs.call_with_retry(Flaky(0)), "ok")

    def test_retries_until_it_works(self):
        flaky = Flaky(2)
        self.assertEqual(jobs.call_with_retry(flaky), "ok")
        self.assertEqual(flaky.calls, 3)

    def test_gives_up_after_three(self):
        flaky = Flaky(10)
        with self.assertRaises(ConnectionError):
            jobs.call_with_retry(flaky)
        self.assertEqual(flaky.calls, 3)


class ReceiptTest(DbTest):
    def test_receipt_is_sent(self):
        order_id = orders.create_order(self.conn, self.ana, LINES)
        jobs.send_receipt(self.conn, order_id, Flaky(0))
        time.sleep(2)   # give the job time to finish
        self.assertEqual(jobs.receipt_status(self.conn, order_id), "sent")

    def test_receipt_survives_one_failure(self):
        order_id = orders.create_order(self.conn, self.ana, LINES)
        jobs.send_receipt(self.conn, order_id, Flaky(1))
        time.sleep(2)
        self.assertEqual(jobs.receipt_status(self.conn, order_id), "sent")

    def test_receipt_marked_failed(self):
        order_id = orders.create_order(self.conn, self.ana, LINES)
        jobs.send_receipt(self.conn, order_id, Flaky(10))
        time.sleep(2)
        self.assertEqual(jobs.receipt_status(self.conn, order_id), "failed")

    def test_one_receipt_per_order(self):
        order_id = orders.create_order(self.conn, self.ana, LINES)
        jobs.send_receipt(self.conn, order_id, Flaky(0)).join()
        with self.assertRaises(Exception):
            jobs.send_receipt(self.conn, order_id, Flaky(0))
