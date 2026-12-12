import unittest

from benchtime import auth, mail
from tests.support import PASSWORD, login, make_app, signup


class PasswordTests(unittest.TestCase):
    def test_hash_is_salted_and_verifies(self):
        first = auth.hash_password(PASSWORD)
        second = auth.hash_password(PASSWORD)
        self.assertNotEqual(first, second)
        self.assertNotIn(PASSWORD, first)
        self.assertTrue(auth.verify_password(PASSWORD, first))
        self.assertFalse(auth.verify_password("something else", first))
        self.assertFalse(auth.verify_password(PASSWORD, "not a hash"))


class SignupLoginTests(unittest.TestCase):
    def setUp(self):
        self.app = make_app()

    def test_signup_creates_a_space_with_its_admin(self):
        token = signup(self.app)
        status, me = self.app.handle("GET", "/me", token)
        self.assertEqual(status, 200)
        self.assertEqual((me["name"], me["role"]), ("Ada Park", "admin"))

    def test_signup_validation(self):
        body = {"space_name": "Riverside", "name": "Ada", "email": "ada@riverside.example"}
        status, _ = self.app.handle("POST", "/signup", body=dict(body, password="short"))
        self.assertEqual(status, 400)
        status, _ = self.app.handle("POST", "/signup", body=dict(body, email="nope", password=PASSWORD))
        self.assertEqual(status, 400)
        signup(self.app)
        status, _ = self.app.handle("POST", "/signup", body=dict(body, password=PASSWORD))
        self.assertEqual(status, 409)

    def test_wrong_password_and_unknown_email_look_the_same(self):
        signup(self.app)
        wrong = self.app.handle("POST", "/login", body={"email": "ada@riverside.example", "password": "x"})
        unknown = self.app.handle("POST", "/login", body={"email": "bo@riverside.example", "password": "x"})
        self.assertEqual(wrong[0], 401)
        self.assertEqual(wrong, unknown)

    def test_login_is_required(self):
        self.assertEqual([self.app.handle("GET", "/me", t)[0] for t in (None, "made-up")], [401, 401])

    def test_logout_ends_the_session(self):
        token = signup(self.app)
        self.assertEqual(self.app.handle("POST", "/logout", token)[0], 200)
        self.assertEqual(self.app.handle("GET", "/me", token)[0], 401)

    def test_unknown_path_is_404(self):
        self.assertEqual(self.app.handle("GET", "/nothing-here"), (404, {"error": "not found"}))
        self.assertEqual(self.app.handle("GET", "/machines/abc", signup(self.app))[0], 404)

    def test_body_must_be_an_object(self):
        status, data = self.app.handle("POST", "/login", body=["ada@riverside.example"])
        self.assertEqual((status, "JSON object" in data["error"]), (400, True))

    def test_expired_session_is_refused(self):
        token = signup(self.app)
        self.app.db.execute("UPDATE sessions SET expires_at = '2020-01-01T00:00'")
        self.assertEqual(self.app.handle("GET", "/me", token)[0], 401)


class PasswordResetTests(unittest.TestCase):
    def setUp(self):
        self.app = make_app()
        self.token = signup(self.app)
        mail.outbox.clear()

    def _code(self):
        return mail.outbox[-1]["text"].split("password: ")[1].split()[0]

    def test_reset_flow(self):
        status, _ = self.app.handle("POST", "/password-reset", body={"email": "ada@riverside.example"})
        self.assertEqual(status, 202)
        self.assertEqual(mail.outbox[-1]["to"], "ada@riverside.example")
        body = {"token": self._code(), "password": "a brand new password"}
        self.assertEqual(self.app.handle("POST", "/password-reset/confirm", body=body)[0], 200)
        self.assertEqual(self.app.handle("GET", "/me", self.token)[0], 401)
        login(self.app, "ada@riverside.example", "a brand new password")
        self.assertEqual(self.app.handle("POST", "/password-reset/confirm", body=body)[0], 400)

    def test_unknown_address_gets_the_same_answer_and_no_mail(self):
        known = self.app.handle("POST", "/password-reset", body={"email": "ada@riverside.example"})
        mail.outbox.clear()
        unknown = self.app.handle("POST", "/password-reset", body={"email": "zed@riverside.example"})
        self.assertEqual(known, unknown)
        self.assertEqual(mail.outbox, [])

    def test_expired_or_wrong_code_is_refused(self):
        self.app.handle("POST", "/password-reset", body={"email": "ada@riverside.example"})
        body = {"token": self._code(), "password": "a brand new password"}
        self.assertEqual(self.app.handle("POST", "/password-reset/confirm", body=dict(body, token="0000"))[0], 400)
        self.assertEqual(self.app.handle("POST", "/password-reset/confirm", body=dict(body, password="short"))[0], 400)
        self.app.db.execute("UPDATE password_resets SET expires_at = '2020-01-01T00:00'")
        self.assertEqual(self.app.handle("POST", "/password-reset/confirm", body=body)[0], 400)
