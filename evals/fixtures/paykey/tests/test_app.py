import unittest

from app import catalog


class CatalogTest(unittest.TestCase):
    def test_price(self):
        self.assertEqual(catalog.price("tea"), 450)
