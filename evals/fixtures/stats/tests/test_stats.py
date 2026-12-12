import unittest

from dashboard.stats import top_customers


class StatsTest(unittest.TestCase):
    def test_top(self):
        orders = [{"customer": c} for c in "abacab"]
        self.assertEqual(top_customers(orders, 2), [("a", 3), ("b", 2)])


if __name__ == "__main__":
    unittest.main()
