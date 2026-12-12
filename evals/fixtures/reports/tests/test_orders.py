import unittest

from reports.orders import sample_orders, table_rows


class OrdersTest(unittest.TestCase):
    def test_rows(self):
        self.assertEqual(table_rows(sample_orders())[0][0], "1")


if __name__ == "__main__":
    unittest.main()
