import unittest

from app import catalog, db, users


class AccountsTest(unittest.TestCase):
    def setUp(self):
        self.conn = db.connect()

    def test_get_user(self):
        self.assertEqual(users.get_user(self.conn, 1)["email"], "ana@example.com")
        self.assertIsNone(users.get_user(self.conn, 99))

    def test_update_price(self):
        catalog.update_price(self.conn, 1, 1500)
        self.assertEqual(catalog.get_product(self.conn, 1)["price_cents"], 1500)


if __name__ == "__main__":
    unittest.main()
