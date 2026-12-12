import unittest

from hivebook.db import open_db
from hivebook.hives import add_hive
from hivebook.inspections import add_inspection
from hivebook.members import add_member
from hivebook.report import hive_summary


class SummaryTest(unittest.TestCase):
    def setUp(self):
        self.conn = open_db(":memory:")
        keeper = add_member(self.conn, "Zoe Whitlock", "Quillby", "2015-04-12")
        add_hive(self.conn, "H-003", keeper, "Chapel Field", 2022)
        add_hive(self.conn, "H-020", keeper, "Chapel Field")
        add_inspection(self.conn, "H-003", "2025-05-10", 8, 9, 1)
        add_inspection(self.conn, "H-003", "2025-04-12", 5, 1, 0)

    def tearDown(self):
        self.conn.close()

    def test_summary_shows_the_latest_inspection(self):
        row = hive_summary(self.conn)[0]
        self.assertEqual(row["tag"], "H-003")
        self.assertEqual(row["member"], "Zoe Whitlock")
        self.assertEqual(row["inspections"], 2)
        self.assertEqual(row["last_inspected"], "2025-05-10")
        self.assertEqual(row["varroa_count"], 9)

    def test_hive_never_inspected(self):
        row = hive_summary(self.conn)[1]
        self.assertEqual(row["inspections"], 0)
        self.assertIsNone(row["last_inspected"])
        self.assertIsNone(row["brood_frames"])
