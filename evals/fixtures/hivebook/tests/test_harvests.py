import unittest

from hivebook.db import open_db
from hivebook.harvests import add_harvest, harvest_value, list_harvests
from hivebook.hives import add_hive
from hivebook.members import add_member


class HarvestsTest(unittest.TestCase):
    def setUp(self):
        self.conn = open_db(":memory:")
        keeper = add_member(self.conn, "Bea Lindqvist", "Sedgewick", "2012-09-01")
        add_hive(self.conn, "H-006", keeper, "Sedge Bank", 2021)
        self.first = add_harvest(self.conn, "H-006", "2024-08-10", 10.0, 4.5)
        add_harvest(self.conn, "H-006", "2025-06-21", 2.5, 4.0)

    def tearDown(self):
        self.conn.close()

    def test_add_returns_the_id(self):
        rows = list_harvests(self.conn, "H-006")
        self.assertEqual(rows[0]["id"], self.first)
        self.assertEqual(rows[0]["weight_kg"], 10.0)
        self.assertEqual(rows[1]["price_per_kg"], 4.0)

    def test_value_of_all_harvests(self):
        self.assertEqual(harvest_value(self.conn), 55.0)

    def test_value_of_one_year(self):
        self.assertEqual(harvest_value(self.conn, 2025), 10.0)
        self.assertEqual(harvest_value(self.conn, 2019), 0)
