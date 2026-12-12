import unittest

from app import ledger, report


class LedgerTest(unittest.TestCase):
    def setUp(self):
        ledger.ENTRIES.clear()

    def test_balance(self):
        ledger.add("ana", 500)
        ledger.add("ana", -200)
        self.assertEqual(ledger.balance("ana"), 300)

    def test_summary(self):
        ledger.add("ben", 100)
        self.assertEqual(report.summary(["ben"]), "ben: 100")

    def test_fingerprint_is_stable(self):
        self.assertEqual(ledger.fingerprint({"a": 1}), ledger.fingerprint({"a": 1}))
