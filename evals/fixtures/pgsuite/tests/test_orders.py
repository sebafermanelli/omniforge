from app import stock
from tests.base import DbTest


class OrdersTest(DbTest):
    def test_cancel_gives_stock_back(self):
        order_id = stock.place_order("ben", "tea", 5)
        stock.cancel_order(order_id)
        self.assertEqual(stock.stock_of("tea"), 10)

    def test_orders_are_counted(self):
        for _ in range(6):
            stock.place_order("ben", "tea", 1)
        self.assertEqual(stock.order_count(), 6)

    def test_ids_start_at_one(self):
        self.assertEqual(stock.place_order("ben", "cup", 1), 1)
