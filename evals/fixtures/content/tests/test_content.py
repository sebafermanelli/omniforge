import unittest

from app import db, mail


class ContentTest(unittest.TestCase):
    def test_seed(self):
        conn = db.connect()
        self.assertEqual(conn.execute("SELECT COUNT(*) FROM orders").fetchone()[0], 2)

    def test_mail_rejects_bad_addresses(self):
        with self.assertRaises(mail.MailError):
            mail.send("nobody", "Hi", "x")
        mail.send("ana@example.com", "Hi", "x")
        self.assertEqual(mail.OUTBOX[-1]["to"], "ana@example.com")


if __name__ == "__main__":
    unittest.main()
