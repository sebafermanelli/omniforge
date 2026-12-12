import unittest

from shop.invoice import invoice_total


class InvoiceTest(unittest.TestCase):
    def test_plain_invoice(self):
        self.assertEqual(invoice_total(100), 100)

    def test_coupon(self):
        self.assertEqual(invoice_total(100, coupon_percent=25), 75)

    def test_late_invoice_adds_fee(self):
        self.assertEqual(invoice_total(100, late=True), 110)


if __name__ == "__main__":
    unittest.main()
