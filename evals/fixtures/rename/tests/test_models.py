import unittest

from crm.api import to_json
from crm.models import from_row


class ModelsTest(unittest.TestCase):
    def test_round_trip(self):
        order = from_row({"id": 1, "customer_name": "Ana", "customer_email": "a@example.com", "total": 1.0})
        self.assertEqual(to_json(order)["customer_name"], "Ana")


if __name__ == "__main__":
    unittest.main()
