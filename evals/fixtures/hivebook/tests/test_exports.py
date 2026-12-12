import os
import tempfile
import unittest

from hivebook.db import open_db
from hivebook.exports import export_yields
from hivebook.harvests import add_harvest
from hivebook.hives import add_hive
from hivebook.members import add_member


class YieldsExportTest(unittest.TestCase):
    def setUp(self):
        self.conn = open_db(":memory:")
        keeper = add_member(self.conn, "Edith Marlowe", "Quillby", "2009-06-30")
        add_hive(self.conn, "H-001", keeper, "Mill Orchard", 2023)
        add_hive(self.conn, "H-002", keeper, "Mill Orchard", 2024)
        add_harvest(self.conn, "H-001", "2025-06-14", 7.5, 4.5)
        add_harvest(self.conn, "H-001", "2025-08-02", 5.0, 4.0)
        self.folder = tempfile.TemporaryDirectory()
        self.path = os.path.join(self.folder.name, "yields.csv")

    def tearDown(self):
        self.conn.close()
        self.folder.cleanup()

    def test_only_hives_with_a_harvest(self):
        self.assertEqual(export_yields(self.conn, self.path), 1)

    def test_file_follows_the_conventions(self):
        export_yields(self.conn, self.path)
        with open(self.path, "rb") as fh:
            data = fh.read()
        self.assertEqual(
            data,
            b"\xef\xbb\xbfhive;member;harvests;total_kg;value;last_harvest\n"
            b"H-001;Edith Marlowe;2;12,5;53,75;02.08.2025\n",
        )
