import unittest

from app import auth, db


class DbTest(unittest.TestCase):
    """Every test gets a fresh database with three customers."""

    def setUp(self):
        self.conn = db.reset()
        self.ana = auth.register(self.conn, "ana@example.com", "ana-secret-1")
        self.ben = auth.register(self.conn, "ben@example.com", "ben-secret-2")
        self.cho = auth.register(self.conn, "cho@example.com", "cho-secret-3")

    def tearDown(self):
        self.conn.close()
