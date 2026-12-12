import unittest

from tests.support import add_machine, add_member, make_app, signup


class MachineTests(unittest.TestCase):
    def setUp(self):
        self.app = make_app()
        self.admin = signup(self.app)
        self.bo_id, self.bo = add_member(self.app, self.admin, "Bo Lindqvist", "bo@riverside.example")
        _, self.steward = add_member(self.app, self.admin, "Cy Okafor", "cy@riverside.example", "steward")

    def test_staff_create_machines(self):
        body = {"name": "  Band  saw ", "hourly_rate": 4}
        self.assertEqual(self.app.handle("POST", "/machines", self.bo, body)[0], 403)
        status, machine = self.app.handle("POST", "/machines", self.steward, body)
        self.assertEqual(status, 201)
        self.assertEqual((machine["name"], machine["category"], machine["hourly_rate"]), ("Band saw", "general", 4))
        self.assertFalse(machine["requires_induction"])

    def test_create_validation(self):
        self.assertEqual(self.app.handle("POST", "/machines", self.admin, {"name": " "})[0], 400)
        for rate in (-1, "12", None, True):
            body = {"name": "Lathe", "hourly_rate": rate}
            self.assertEqual(self.app.handle("POST", "/machines", self.admin, body)[0], 400, rate)

    def test_list_and_search_stay_inside_the_space(self):
        add_machine(self.app, self.admin, "Laser cutter")
        add_machine(self.app, self.admin, "CNC router", "cnc", 30)
        other_admin = signup(self.app, "Harbour Workshop", "Edo Marsh", "edo@harbour.example")
        foreign = add_machine(self.app, other_admin, "Laser engraver")
        names = [m["name"] for m in self.app.handle("GET", "/machines", self.bo)[1]["machines"]]
        self.assertEqual(names, ["CNC router", "Laser cutter"])
        found = self.app.handle("GET", "/machines", self.bo, query={"q": "laser"})[1]["machines"]
        self.assertEqual([m["name"] for m in found], ["Laser cutter"])
        self.assertEqual(self.app.handle("GET", f"/machines/{foreign}", self.bo)[0], 404)

    def test_delete(self):
        machine_id = add_machine(self.app, self.admin)
        other_admin = signup(self.app, "Harbour Workshop", "Edo Marsh", "edo@harbour.example")
        self.assertEqual(self.app.handle("DELETE", f"/machines/{machine_id}", other_admin)[0], 404)
        self.assertEqual(self.app.handle("DELETE", f"/machines/{machine_id}", self.admin)[0], 200)
        self.assertEqual(self.app.handle("GET", f"/machines/{machine_id}", self.admin)[0], 404)

    def test_inductions_are_signed_by_staff_for_members_of_the_space(self):
        machine_id = add_machine(self.app, self.admin, requires_induction=True)
        path = f"/machines/{machine_id}/inductions"
        self.assertEqual(self.app.handle("POST", path, self.bo, {"member_id": self.bo_id})[0], 403)
        for _ in range(2):
            self.assertEqual(self.app.handle("POST", path, self.steward, {"member_id": self.bo_id})[0], 201)
        other_admin = signup(self.app, "Harbour Workshop", "Edo Marsh", "edo@harbour.example")
        outsider = self.app.handle("GET", "/me", other_admin)[1]["id"]
        self.assertEqual(self.app.handle("POST", path, self.steward, {"member_id": outsider})[0], 404)
        self.assertEqual(self.app.handle("POST", path, self.steward, {"member_id": "x"})[0], 404)

    def test_manuals(self):
        status, data = self.app.handle("GET", "/manuals", self.bo)
        self.assertEqual(status, 200)
        self.assertIn("laser-cutter.txt", data["manuals"])
        status, data = self.app.handle("GET", "/manuals", self.bo, query={"file": "bandsaw.txt"})
        self.assertEqual(status, 200)
        self.assertIn("push stick", data["text"])
        self.assertEqual(self.app.handle("GET", "/manuals", self.bo, query={"file": "kiln.txt"})[0], 404)
