import unittest

from toolshed import fees


class FeeTests(unittest.TestCase):
    def test_late_fee(self):
        self.assertEqual(fees.late_fee_cents(5, 50), 250)

    def test_format_cents(self):
        self.assertEqual(fees.format_cents(1250), "$12.50")
        self.assertEqual(fees.format_cents(5), "$0.05")


if __name__ == "__main__":
    unittest.main()
