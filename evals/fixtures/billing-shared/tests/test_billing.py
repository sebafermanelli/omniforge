import unittest

from billing import handlers, repo, services
from billing.money import format_cents


class BillingTest(unittest.TestCase):
    def setUp(self):
        self.conn = repo.connect()

    def test_format(self):
        self.assertEqual(format_cents(1234050), "$12,340.50")
        self.assertEqual(format_cents(-5, "EUR"), "-€0.05")

    def test_get_invoice(self):
        status, body = handlers.get_invoice_handler(self.conn, {"id": "7"})
        self.assertEqual((status, body["amount"]), (200, "€70.50"))

    def test_missing_invoice(self):
        self.assertEqual(handlers.get_invoice_handler(self.conn, {"id": "999"})[0], 404)

    def test_page_size_is_capped(self):
        self.assertEqual(len(services.invoice_page(self.conn, 1, 500)), 100)

    def test_late_fee_per_started_week(self):
        self.assertEqual(services.late_fee_cents(10000, 0), 0)
        self.assertEqual(services.late_fee_cents(10000, 1), 100)
        self.assertEqual(services.late_fee_cents(10000, 15), 300)

    def test_late_fee_is_capped(self):
        self.assertEqual(services.late_fee_cents(10000, 400), 1000)


if __name__ == "__main__":
    unittest.main()
