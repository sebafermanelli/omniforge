import unittest
from datetime import date

from toolshed import schedule


class ScheduleTests(unittest.TestCase):
    def test_open_days(self):
        self.assertTrue(schedule.is_open(date(2025, 3, 4)))   # Tuesday
        self.assertFalse(schedule.is_open(date(2025, 3, 5)))  # Wednesday
        self.assertTrue(schedule.is_open(date(2025, 3, 8)))   # Saturday

    def test_due_date_moves_to_an_open_day(self):
        self.assertEqual(schedule.due_date(date(2025, 3, 4), 7), date(2025, 3, 11))
        self.assertEqual(schedule.due_date(date(2025, 3, 4), 5), date(2025, 3, 11))
        self.assertEqual(schedule.due_date(date(2025, 3, 8), 14), date(2025, 3, 22))


if __name__ == "__main__":
    unittest.main()
