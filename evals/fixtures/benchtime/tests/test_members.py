import unittest

from tests.support import PASSWORD, add_member, make_app, signup


class MemberTests(unittest.TestCase):
    def setUp(self):
        self.app = make_app()
        self.admin = signup(self.app)
        self.bo_id, self.bo = add_member(self.app, self.admin, "Bo Lindqvist", "bo@riverside.example")

    def test_profile_update(self):
        status, me = self.app.handle("PATCH", "/me", self.bo, {"name": " Bo  L. ", "phone": "555 0142"})
        self.assertEqual(status, 200)
        self.assertEqual((me["name"], me["phone"], me["email"]), ("Bo L.", "555 0142", "bo@riverside.example"))
        self.assertEqual(self.app.handle("GET", "/me", self.bo)[1], me)

    def test_profile_update_validation(self):
        self.assertEqual(self.app.handle("PATCH", "/me", self.bo, {"name": "  "})[0], 400)
        self.assertEqual(self.app.handle("PATCH", "/me", self.bo, {"email": "bo"})[0], 400)
        taken = self.app.handle("PATCH", "/me", self.bo, {"email": "ada@riverside.example"})
        self.assertEqual(taken[0], 409)

    def test_only_admins_add_members(self):
        body = {"name": "Cy Okafor", "email": "cy@riverside.example", "password": PASSWORD}
        self.assertEqual(self.app.handle("POST", "/members", self.bo, body)[0], 403)
        status, member = self.app.handle("POST", "/members", self.admin, body)
        self.assertEqual(status, 201)
        self.assertEqual(member["role"], "member")
        self.assertEqual(self.app.handle("POST", "/members", self.admin, body)[0], 409)
        bad_role = dict(body, email="di@riverside.example", role="owner")
        self.assertEqual(self.app.handle("POST", "/members", self.admin, bad_role)[0], 400)

    def test_directory_lists_only_the_callers_space(self):
        other_admin = signup(self.app, "Harbour Workshop", "Edo Marsh", "edo@harbour.example")
        status, data = self.app.handle("GET", "/members", self.bo)
        self.assertEqual(status, 200)
        self.assertEqual([m["name"] for m in data["members"]], ["Ada Park", "Bo Lindqvist"])
        names = [m["name"] for m in self.app.handle("GET", "/members", other_admin)[1]["members"]]
        self.assertEqual(names, ["Edo Marsh"])

    def test_admin_changes_roles_inside_the_space(self):
        path = f"/members/{self.bo_id}/role"
        self.assertEqual(self.app.handle("POST", path, self.bo, {"role": "steward"})[0], 403)
        self.assertEqual(self.app.handle("POST", path, self.admin, {"role": "boss"})[0], 400)
        status, member = self.app.handle("POST", path, self.admin, {"role": "steward"})
        self.assertEqual((status, member["role"]), (200, "steward"))
        other_admin = signup(self.app, "Harbour Workshop", "Edo Marsh", "edo@harbour.example")
        self.assertEqual(self.app.handle("POST", path, other_admin, {"role": "admin"})[0], 404)
        me = self.app.handle("GET", "/me", self.admin)[1]
        self.assertEqual(self.app.handle("POST", f"/members/{me['id']}/role", self.admin, {"role": "member"})[0], 409)
