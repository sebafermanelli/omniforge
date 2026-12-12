from app import stock
from tests.base import DbTest


class ItemsTest(DbTest):
    def test_stock_cannot_go_negative(self):
        with self.assertRaises(RuntimeError):
            stock.add_item("pot", -1)

    def test_new_item(self):
        stock.add_item("pot", 7)
        self.assertEqual(stock.stock_of("pot"), 7)

    def test_two_items_at_the_start(self):
        self.assertEqual(stock.stock_of("tea") + stock.stock_of("cup"), 13)
