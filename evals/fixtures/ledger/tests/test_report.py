import unittest

from ledger.report import daily_total


class ReportTest(unittest.TestCase):
    def test_total_of_a_day(self):
        orders = [{"id": 1, "amount": 100.0}, {"id": 2, "amount": 50.0, "discount": 0.1}]
        self.assertAlmostEqual(daily_total(orders), 145.0)


if __name__ == "__main__":
    unittest.main()
