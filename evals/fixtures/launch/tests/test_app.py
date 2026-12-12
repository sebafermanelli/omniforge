import unittest

from app import auth, billing, db, notes


class AppTest(unittest.TestCase):
    def setUp(self):
        self.conn = db.connect()
        self.conn.execute("INSERT INTO teams (id, name) VALUES (1, 'acme')")
        auth.signup(self.conn, 1, "ana@example.com", "secret-1")

    def test_login(self):
        self.assertEqual(auth.login(self.conn, "ana@example.com", "secret-1")["team_id"], 1)
        self.assertIsNone(auth.login(self.conn, "ana@example.com", "wrong"))

    def test_notes(self):
        session = auth.login(self.conn, "ana@example.com", "secret-1")
        note_id = notes.create_note(self.conn, session, "Hello", "First note")
        self.assertEqual(notes.get_note(self.conn, session, note_id)["title"], "Hello")
        self.assertEqual(len(notes.list_notes(self.conn, session)), 1)

    def test_paid_invoice_adds_credit(self):
        inv = billing.create_invoice(self.conn, 1, 49.0)
        self.assertEqual(billing.handle_event(self.conn, {"id": "evt_1", "type": "invoice.paid", "invoice_id": inv}), 200)
        self.assertEqual(self.conn.execute("SELECT credit FROM teams WHERE id = 1").fetchone()[0], 49.0)
