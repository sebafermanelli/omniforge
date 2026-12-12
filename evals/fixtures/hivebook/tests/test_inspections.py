import unittest

from hivebook.db import open_db
from hivebook.hives import add_hive, list_hives
from hivebook.inspections import add_inspection, list_inspections
from hivebook.members import add_member


class InspectionsTest(unittest.TestCase):
    def setUp(self):
        self.conn = open_db(":memory:")
        keeper = add_member(self.conn, "Edith Marlowe", "Quillby", "2009-06-30")
        add_hive(self.conn, "H-002", keeper, "Mill Orchard", 2024)
        add_hive(self.conn, "H-001", keeper, "Mill Orchard", 2023)
        add_inspection(self.conn, "H-001", "2025-05-10", 8, 0, 0, "calm")
        add_inspection(self.conn, "H-002", "2025-04-12", 6, 3, 0)
        add_inspection(self.conn, "H-001", "2025-07-05", 3, 2, 1)

    def tearDown(self):
        self.conn.close()

    def test_hives_are_listed_by_tag(self):
        self.assertEqual([h["tag"] for h in list_hives(self.conn)], ["H-001", "H-002"])

    def test_list_is_oldest_first(self):
        rows = list_inspections(self.conn)
        self.assertEqual([r["inspected_on"] for r in rows],
                         ["2025-04-12", "2025-05-10", "2025-07-05"])
        self.assertEqual(rows[0]["varroa_count"], 3)
        self.assertEqual(rows[1]["notes"], "calm")

    def test_list_for_one_hive(self):
        rows = list_inspections(self.conn, "H-001")
        self.assertEqual([r["brood_frames"] for r in rows], [8, 3])

    def test_sort_by_a_count_puts_the_highest_first(self):
        rows = list_inspections(self.conn, sort="brood_frames")
        self.assertEqual([r["brood_frames"] for r in rows], [8, 6, 3])

    def test_unknown_sort_field(self):
        with self.assertRaises(ValueError):
            list_inspections(self.conn, sort="notes; DROP TABLE hives")

    def test_unknown_hive(self):
        with self.assertRaises(LookupError):
            add_inspection(self.conn, "H-999", "2025-05-10", 5)
