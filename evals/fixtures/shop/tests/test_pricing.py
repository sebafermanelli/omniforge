import unittest

from shop.pricing import apply_coupons, apply_discount


class PricingTest(unittest.TestCase):
    def test_ten_percent_off(self):
        self.assertEqual(apply_discount(200, 10), 180)

    def test_no_discount(self):
        self.assertEqual(apply_discount(50, 0), 50)

    def test_two_coupons(self):
        self.assertEqual(apply_coupons(100, [10, 10]), 81)


if __name__ == "__main__":
    unittest.main()
