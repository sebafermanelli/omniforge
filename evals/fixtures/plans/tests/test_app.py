import unittest

from app import auth, db, members, notes, tools


class AppTest(unittest.TestCase):
    def setUp(self):
        self.conn = db.connect()
        self.conn.execute("INSERT INTO teams (id, name) VALUES (1, 'acme')")
        self.conn.execute("INSERT INTO users (team_id, email, password, role) VALUES (1, 'ana@example.com', ?, 'admin')", (auth.hash_password("secret-1"),))
        self.session = auth.login(self.conn, "ana@example.com", "secret-1")

    def test_login(self):
        self.assertEqual(self.session["role"], "admin")
        self.assertIsNone(auth.login(self.conn, "ana@example.com", "wrong"))

    def test_notes(self):
        note_id = notes.create_note(self.conn, self.session, "Hello", "First note")
        self.assertEqual(notes.get_note(self.conn, self.session, note_id)["title"], "Hello")
        self.assertEqual(tools.import_notes(self.conn, self.session, [{"title": "a", "body": "b"}]), 1)
        self.assertIsNotNone(tools.duplicate_note(self.conn, self.session, note_id))
        self.assertEqual(len(notes.list_notes(self.conn, self.session)), 3)

    def test_members(self):
        new_id = members.add_member(self.conn, self.session, "Ben@Example.com", "secret-2")
        self.assertEqual([m["id"] for m in members.list_members(self.conn, self.session)], [1, new_id])
