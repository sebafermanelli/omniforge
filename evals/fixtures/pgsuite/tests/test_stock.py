from app import stock
from tests.base import DbTest


class StockTest(DbTest):
    def test_order_takes_stock(self):
        stock.place_order("ana", "tea", 4)
        self.assertEqual(stock.stock_of("tea"), 6)

    def test_cannot_order_more_than_there_is(self):
        with self.assertRaises(RuntimeError):
            stock.place_order("ana", "cup", 4)
        self.assertEqual(stock.stock_of("cup"), 3)
        self.assertEqual(stock.order_count(), 0)

    def test_duplicate_sku_refused(self):
        with self.assertRaises(RuntimeError):
            stock.add_item("tea", 1)
