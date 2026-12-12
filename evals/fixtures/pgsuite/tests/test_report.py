from app import maintenance, stock
from tests.base import DbTest


class ReportTest(DbTest):
    def test_report_total(self):
        self.assertEqual(maintenance.rebuild_stock_report(), 13)

    def test_report_after_an_order(self):
        stock.place_order("cho", "tea", 2)
        self.assertEqual(maintenance.rebuild_stock_report(), 11)

    def test_report_with_no_items(self):
        stock.place_order("cho", "cup", 3)
        self.assertEqual(maintenance.rebuild_stock_report(), 10)
