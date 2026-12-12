import time

from app import maintenance, stock
from tests.base import DbTest


class HealthTest(DbTest):
    def test_no_lock_is_left_after_orders(self):
        for _ in range(8):
            stock.place_order("dee", "tea", 1)
            self.assertEqual(maintenance.stuck_locks(), 0)
            time.sleep(0.2)

    def test_no_lock_is_left_after_the_report(self):
        maintenance.rebuild_stock_report(seconds=0.2)
        for _ in range(8):
            self.assertEqual(maintenance.stuck_locks(), 0)
            time.sleep(0.2)
