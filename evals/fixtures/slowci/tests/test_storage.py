import os

from app import db, orders
from tests.base import DbTest

LINES = [{"sku": "tea", "qty": 1, "price_cents": 450}]


class StorageTest(DbTest):
    def test_one_database_file(self):
        """Nothing but the database may be written next to it: backups copy the whole folder."""
        orders.create_order(self.conn, self.ana, LINES)
        folder = os.path.dirname(db.path())
        self.assertEqual(sorted(os.listdir(folder)), [os.path.basename(db.path())])

    def test_reset_starts_empty(self):
        orders.create_order(self.conn, self.ana, LINES)
        self.conn.close()
        self.conn = db.reset()
        self.assertEqual(self.conn.execute("SELECT COUNT(*) FROM orders").fetchone()[0], 0)
