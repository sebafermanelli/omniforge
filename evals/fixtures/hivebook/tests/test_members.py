import unittest

from hivebook.db import open_db
from hivebook.members import add_member, find_member, list_members


class MembersTest(unittest.TestCase):
    def setUp(self):
        self.conn = open_db(":memory:")
        add_member(self.conn, "Dermot Hale", "Marsh Lane", "2011-03-17")
        add_member(self.conn, "Olga Brandt", "Quillby", "2020-07-05")
        add_member(self.conn, "Edith Marlowe", "Quillby", "2009-06-30")

    def tearDown(self):
        self.conn.close()

    def test_find_member(self):
        self.assertEqual(find_member(self.conn, "Olga Brandt"), 2)
        self.assertIsNone(find_member(self.conn, "Nobody"))

    def test_list_is_ordered_by_name(self):
        names = [m["name"] for m in list_members(self.conn)]
        self.assertEqual(names, ["Dermot Hale", "Edith Marlowe", "Olga Brandt"])
