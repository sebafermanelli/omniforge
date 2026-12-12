import unittest

from store.db import connect


class StoreTest(unittest.TestCase):
    def test_schema(self):
        conn = connect()
        conn.execute("INSERT INTO customers (email, name) VALUES ('a@example.com', 'Ana')")
        self.assertEqual(conn.execute("SELECT COUNT(*) FROM customers").fetchone()[0], 1)

    def test_migrate_twice_is_safe(self):
        conn = connect()
        from store.migrations import migrate
        migrate(conn)
        self.assertEqual(conn.execute("SELECT COUNT(*) FROM schema_version").fetchone()[0] >= 1, True)


if __name__ == "__main__":
    unittest.main()
