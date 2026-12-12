import unittest
from datetime import date

from toolshed import catalog, db, members


class ShedCase(unittest.TestCase):
    """A fresh in-memory shed with two members and three tools."""

    def setUp(self):
        self.conn = db.connect(":memory:")
        db.init_schema(self.conn)
        catalog._availability.clear()
        self.today = date(2025, 3, 4)  # a Tuesday
        self.ada = members.add_member(self.conn, "Ada Okafor", "+15550101")
        self.bo = members.add_member(self.conn, "Bo Lindqvist", None, tier="concession")
        self.drill = catalog.add_tool(self.conn, "Cordless drill", "power", 7, 75, 4000)
        self.saw = catalog.add_tool(self.conn, "Tenon saw", "hand", 14, 0, 0)
        self.ladder = catalog.add_tool(self.conn, "Step ladder", "access", 7, None, None)

    def tearDown(self):
        self.conn.close()
