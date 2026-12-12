import unittest

from service.auth import login


class LoginTest(unittest.TestCase):
    def test_valid_login_returns_a_token(self):
        result = login({"email": "ana@example.com", "password": "correct-horse-battery"})
        self.assertTrue(result["ok"])
        self.assertEqual(len(result["token"]), 32)

    def test_wrong_password_is_rejected(self):
        self.assertEqual(login({"email": "ana@example.com", "password": "nope"}),
                         {"ok": False, "error": "invalid credentials"})


if __name__ == "__main__":
    unittest.main()
