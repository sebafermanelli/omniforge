import unittest
from datetime import datetime

from benchtime import util


class UtilTests(unittest.TestCase):
    def test_parse_and_format_round_trip(self):
        moment = util.parse_time("2026-03-02T09:30")
        self.assertEqual((moment, util.format_time(moment)), (datetime(2026, 3, 2, 9, 30), "2026-03-02T09:30"))
        self.assertEqual((util.now().second, len(util.now_text())), (0, 16))

    def test_hours_between(self):
        self.assertEqual(util.hours_between("2026-03-02T09:00", "2026-03-02T11:30"), 2.5)

    def test_month_bounds(self):
        self.assertEqual(util.month_bounds("2026-03"), ("2026-03-01T00:00", "2026-04-01T00:00"))
        self.assertEqual(util.month_bounds("2026-12"), ("2026-12-01T00:00", "2027-01-01T00:00"))
        with self.assertRaises(ValueError):
            util.month_bounds("March")

    def test_format_money(self):
        self.assertEqual(util.format_money(12.5), "12.50")
        self.assertEqual(util.format_money(0), "0.00")
        self.assertEqual(util.format_money(7), "7.00")
        self.assertEqual(util.format_money(99.999), "100.00")

    def test_clean_text(self):
        self.assertEqual(util.clean_text("  Laser   cutter \n"), "Laser cutter")
        self.assertEqual(util.clean_text(None), "")
        self.assertEqual(util.clean_text("abcdef", 3), "abc")

    def test_as_int(self):
        self.assertEqual((util.as_int(4), util.as_int("17")), (4, 17))
        self.assertEqual([util.as_int(value) for value in ("4 or 5", True, None)], [None] * 3)
