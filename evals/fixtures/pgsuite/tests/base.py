import unittest

from app import db, stock


class DbTest(unittest.TestCase):
    """Every test starts from empty tables with two items."""

    def setUp(self):
        db.reset()
        stock.add_item("tea", 10)
        stock.add_item("cup", 3)
