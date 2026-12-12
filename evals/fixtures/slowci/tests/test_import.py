from app import orders
from tests.base import DbTest


def rows(n):
    return [{"sku": f"sku-{i}", "qty": 1 + i % 3, "price_cents": 100 + i} for i in range(n)]


class ImportTest(DbTest):
    def test_imports_every_row(self):
        self.assertEqual(orders.import_orders(self.conn, self.ana, rows(400)), 400)
        self.assertEqual(self.conn.execute("SELECT COUNT(*) FROM orders").fetchone()[0], 400)

    def test_last_row_is_imported(self):
        orders.import_orders(self.conn, self.ana, rows(50))
        self.assertEqual(self.conn.execute("SELECT COUNT(*) FROM lines WHERE sku = 'sku-49'").fetchone()[0], 1)

    def test_totals(self):
        orders.import_orders(self.conn, self.ben, rows(3))
        self.assertEqual(sorted(o["total_cents"] for o in orders.list_orders(self.conn, self.ben)), [100, 202, 306])

    def test_rows_without_quantity_are_skipped(self):
        bad = [{"sku": "x", "qty": 0, "price_cents": 100}, {"sku": "y", "qty": 2, "price_cents": 100}]
        self.assertEqual(orders.import_orders(self.conn, self.ana, bad), 1)

    def test_import_is_for_one_user(self):
        orders.import_orders(self.conn, self.ana, rows(5))
        self.assertEqual(orders.list_orders(self.conn, self.ben), [])
