import unittest

from app.partner import PartnerClient


class PartnerTest(unittest.TestCase):
    def test_list_passes_the_page(self):
        seen = []
        client = PartnerClient(lambda path, params: seen.append((path, params)) or {"items": [], "page": 1, "total_pages": 1})
        client.list_customers()
        self.assertEqual(seen, [("/customers", {"page": 1})])


if __name__ == "__main__":
    unittest.main()
