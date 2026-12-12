import unittest

from clinic import bookings, patients, payments, store


class ClinicTest(unittest.TestCase):
    def setUp(self):
        self.conn = store.connect()
        self.ana = {"patient_id": patients.register(self.conn, "ana@example.com", "Ana")}

    def test_book_and_list(self):
        bookings.book(self.conn, self.ana, "Dr. Ruiz", "2099-03-01T10:00:00", 30.0)
        self.assertEqual(len(bookings.my_bookings(self.conn, self.ana)), 1)

    def test_slot_taken(self):
        bookings.book(self.conn, self.ana, "Dr. Ruiz", "2099-03-01T10:00:00", 30.0)
        with self.assertRaises(ValueError):
            bookings.book(self.conn, self.ana, "Dr. Ruiz", "2099-03-01T10:00:00", 30.0)

    def test_split(self):
        self.assertEqual(payments.split_deposit(30.0, 2), 15.0)
