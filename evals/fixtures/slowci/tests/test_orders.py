from app import orders
from tests.base import DbTest

LINES = [{"sku": "tea", "qty": 2, "price_cents": 450}, {"sku": "cup", "qty": 1, "price_cents": 1200}]


class OrdersTest(DbTest):
    def test_total(self):
        order_id = orders.create_order(self.conn, self.ana, LINES)
        self.assertEqual(orders.order_total(self.conn, order_id), 2100)

    def test_lines_are_stored(self):
        order_id = orders.create_order(self.conn, self.ana, LINES)
        self.assertEqual(self.conn.execute("SELECT COUNT(*) FROM lines WHERE order_id = ?", (order_id,)).fetchone()[0], 2)

    def test_list_is_per_user(self):
        orders.create_order(self.conn, self.ana, LINES)
        orders.create_order(self.conn, self.ben, LINES)
        self.assertEqual(len(orders.list_orders(self.conn, self.ana)), 1)

    def test_list_newest_first(self):
        first = orders.create_order(self.conn, self.ana, LINES)
        second = orders.create_order(self.conn, self.ana, LINES)
        self.assertEqual([o["id"] for o in orders.list_orders(self.conn, self.ana)], [second, first])

    def test_list_is_bounded(self):
        for _ in range(120):
            orders.create_order(self.conn, self.cho, LINES)
        self.assertEqual(len(orders.list_orders(self.conn, self.cho, limit=500)), 100)

    def test_unknown_user_refused(self):
        with self.assertRaises(Exception):
            orders.create_order(self.conn, 999, LINES)
