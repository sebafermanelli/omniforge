import unittest

from tests.support import add_machine, add_member, book, make_app, signup


class ReportTests(unittest.TestCase):
    def setUp(self):
        self.app = make_app()
        self.admin = signup(self.app)
        _, self.bo = add_member(self.app, self.admin, "Bo Lindqvist", "bo@riverside.example")
        _, self.steward = add_member(self.app, self.admin, "Cy Okafor", "cy@riverside.example", "steward")
        self.laser = add_machine(self.app, self.admin)
        self.router = add_machine(self.app, self.admin, "CNC router", "cnc", 250)
        book(self.app, self.bo, self.laser, "2031-03-03T10:00", "2031-03-03T12:00")
        book(self.app, self.bo, self.laser, "2031-03-10T10:00", "2031-03-10T11:30")
        book(self.app, self.admin, self.router, "2031-03-04T09:00", "2031-03-04T14:00")
        _, dropped = book(self.app, self.bo, self.router, "2031-03-20T09:00", "2031-03-20T10:00")
        self.app.handle("DELETE", f"/bookings/{dropped['id']}", self.bo)
        book(self.app, self.bo, self.laser, "2031-04-01T10:00", "2031-04-01T11:00")
        other_admin = signup(self.app, "Harbour Workshop", "Edo Marsh", "edo@harbour.example")
        lathe = add_machine(self.app, other_admin, "Lathe")
        book(self.app, other_admin, lathe, "2031-03-03T10:00", "2031-03-03T12:00")

    def test_usage_per_machine(self):
        status, report = self.app.handle("GET", "/reports/usage", self.steward, query={"month": "2031-03"})
        self.assertEqual(status, 200)
        self.assertEqual(report["machines"], [
            {"machine_id": self.router, "name": "CNC router", "bookings": 1, "hours": 5.0, "revenue": 1250.0},
            {"machine_id": self.laser, "name": "Laser cutter", "bookings": 2, "hours": 3.5, "revenue": 43.75},
        ])
        self.assertEqual(report["total"], 1293.75)

    def test_usage_of_a_quiet_month(self):
        report = self.app.handle("GET", "/reports/usage", self.admin, query={"month": "2031-04"})[1]
        self.assertEqual((report["total"], report["total_display"]), (12.5, "12.50"))
        empty = self.app.handle("GET", "/reports/usage", self.admin, query={"month": "2031-05"})[1]
        self.assertEqual((empty["machines"], empty["total_display"]), ([], "0.00"))

    def test_reports_are_for_staff(self):
        self.assertEqual(self.app.handle("GET", "/reports/usage", self.bo)[0], 403)
        self.assertEqual(self.app.handle("GET", "/reports/export", self.steward)[0], 403)
        self.assertEqual(self.app.handle("GET", "/reports/usage", self.admin, query={"month": "soon"})[0], 400)

    def test_export_has_one_line_per_live_booking(self):
        status, export = self.app.handle("GET", "/reports/export", self.admin, query={"month": "2031-03"})
        self.assertEqual(status, 200)
        self.assertEqual(export["filename"], "bookings-2031-03.csv")
        self.assertEqual(export["content"].splitlines(), [
            "starts_at,machine,member,hours,cost",
            "2031-03-03T10:00,Laser cutter,Bo Lindqvist,2.0,25.00",
            "2031-03-04T09:00,CNC router,Ada Park,5.0,1250.00",
            "2031-03-10T10:00,Laser cutter,Bo Lindqvist,1.5,18.75",
        ])
