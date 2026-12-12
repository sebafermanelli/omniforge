from app import auth
from tests.base import DbTest


class AuthTest(DbTest):
    def test_login(self):
        self.assertEqual(auth.login(self.conn, "ana@example.com", "ana-secret-1"), self.ana)

    def test_wrong_password(self):
        self.assertIsNone(auth.login(self.conn, "ana@example.com", "ben-secret-2"))

    def test_unknown_email(self):
        self.assertIsNone(auth.login(self.conn, "zed@example.com", "ana-secret-1"))

    def test_email_is_normalized(self):
        self.assertEqual(auth.login(self.conn, " Ana@Example.com ", "ana-secret-1"), self.ana)

    def test_duplicate_email_refused(self):
        with self.assertRaises(Exception):
            auth.register(self.conn, "ANA@example.com", "other-secret-9")

    def test_hash_is_salted(self):
        self.assertNotEqual(auth.hash_password("same"), auth.hash_password("same"))

    def test_work_factor_is_stored(self):
        stored = self.conn.execute("SELECT password FROM users WHERE id = ?", (self.ana,)).fetchone()[0]
        self.assertGreaterEqual(int(stored.split("$")[0]), 100_000)
