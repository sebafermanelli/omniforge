import unittest

from shopapi.db import connect, get_balance, get_customer
from shopapi.payments import charge_order


class Gateway:
    def charge(self, order_id, amount):
        return True


class ShopApiTest(unittest.TestCase):
    def test_customer(self):
        self.assertEqual(get_customer(connect(), 3)[1], "Customer 3")

    def test_balance(self):
        self.assertEqual(get_balance(connect(), 1), 100.0)

    def test_charge(self):
        order = {"id": 1, "total": 10.0, "status": "new"}
        self.assertEqual(charge_order(order, Gateway()), {"ok": True})
        self.assertEqual(order["status"], "paid")


if __name__ == "__main__":
    unittest.main()
