import unittest

from crm import db


class CrmTest(unittest.TestCase):
    def test_schema(self):
        conn = db.connect(":memory:")
        conn.execute("INSERT INTO customers (email) VALUES ('a@example.com')")
        self.assertEqual(conn.execute("SELECT COUNT(*) FROM customers").fetchone()[0], 1)
