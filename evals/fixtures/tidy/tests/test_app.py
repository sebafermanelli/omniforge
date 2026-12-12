import json
import unittest
from datetime import date

from app import export, shipping

ORDERS = [{"id": 1, "customer": "ana", "total_cents": 1200, "day": date(2026, 3, 2)}]


class ExportTest(unittest.TestCase):
    def test_json(self):
        self.assertEqual(json.loads(export.export_orders(ORDERS))[0]["day"], "2026-03-02")

    def test_csv(self):
        self.assertEqual(export.export_orders(ORDERS, "csv").splitlines()[1], "1,ana,1200,2026-03-02")

    def test_unknown_format(self):
        with self.assertRaises(ValueError):
            export.export_orders(ORDERS, "pdf")

    def test_name(self):
        self.assertEqual(export.export_name(date(2026, 3, 2)), "orders-2026-03-02.json")


class ShippingTest(unittest.TestCase):
    def test_free(self):
        self.assertTrue(shipping.is_free(5000))
        self.assertFalse(shipping.is_free(4999))
