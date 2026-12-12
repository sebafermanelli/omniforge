import unittest

from store.cart import cart_lines
from store.money import format_price


class MoneyTest(unittest.TestCase):
    def test_format(self):
        self.assertEqual(format_price(1234.5, "USD"), "$1,234.50")

    def test_euro(self):
        self.assertEqual(format_price(10, "EUR"), "€10.00")

    def test_cart(self):
        self.assertEqual(cart_lines([("pen", 2)]), ["pen: $2.00"])


if __name__ == "__main__":
    unittest.main()
