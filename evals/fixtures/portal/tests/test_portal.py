import unittest

from portal.db import connect, find_user_by_email
from portal.files import list_attachments
from portal.handlers import invoices_page


class PortalTest(unittest.TestCase):
    def test_find_user(self):
        self.assertEqual(find_user_by_email(connect(), "ana@example.com")[2], "Ana Paz")

    def test_invoices_page(self):
        self.assertEqual(len(invoices_page(connect(), {"user_id": 1})), 2)

    def test_attachments(self):
        self.assertEqual(list_attachments(), ["hello.txt"])


if __name__ == "__main__":
    unittest.main()
