import unittest

from tests.support import add_machine, add_member, book, make_app, signup


class BookingTests(unittest.TestCase):
    def setUp(self):
        self.app = make_app()
        self.admin = signup(self.app)
        self.bo_id, self.bo = add_member(self.app, self.admin, "Bo Lindqvist", "bo@riverside.example")
        _, self.cy = add_member(self.app, self.admin, "Cy Okafor", "cy@riverside.example")
        self.laser = add_machine(self.app, self.admin)

    def test_booking_is_priced_by_the_hour(self):
        status, booking = book(self.app, self.bo, self.laser, "2031-03-03T10:00", "2031-03-03T13:00", "sign blanks")
        self.assertEqual(status, 201)
        self.assertEqual((booking["cost"], booking["status"], booking["note"]), (37.5, "booked", "sign blanks"))
        self.assertEqual(booking["member_id"], self.bo_id)
        self.assertEqual(self.app.handle("GET", f"/bookings/{booking['id']}", self.bo), (200, booking))

    def test_machine_of_another_space_cannot_be_booked(self):
        other_admin = signup(self.app, "Harbour Workshop", "Edo Marsh", "edo@harbour.example")
        status, _ = book(self.app, other_admin, self.laser, "2031-03-03T10:00", "2031-03-03T11:00")
        self.assertEqual(status, 404)

    def test_overlapping_slot_is_refused(self):
        self.assertEqual(book(self.app, self.bo, self.laser, "2031-03-03T10:00", "2031-03-03T12:00")[0], 201)
        for starts_at, ends_at in (("2031-03-03T11:00", "2031-03-03T13:00"),
                                   ("2031-03-03T09:00", "2031-03-03T10:30"),
                                   ("2031-03-03T10:30", "2031-03-03T11:30"),
                                   ("2031-03-03T09:00", "2031-03-03T14:00")):
            status, data = book(self.app, self.cy, self.laser, starts_at, ends_at)
            self.assertEqual((status, data["error"]), (409, "slot already taken"))
        router = add_machine(self.app, self.admin, "CNC router", "cnc", 30)
        self.assertEqual(book(self.app, self.cy, router, "2031-03-03T11:00", "2031-03-03T13:00")[0], 201)

    def test_cancelling_frees_the_slot(self):
        _, booking = book(self.app, self.bo, self.laser, "2031-03-03T10:00", "2031-03-03T12:00")
        path = f"/bookings/{booking['id']}"
        self.assertEqual(self.app.handle("DELETE", path, self.cy)[0], 403)
        self.assertEqual(self.app.handle("DELETE", path, self.bo)[0], 200)
        self.assertEqual(self.app.handle("DELETE", path, self.bo)[0], 409)
        self.assertEqual(self.app.handle("GET", path, self.bo)[1]["status"], "cancelled")
        self.assertEqual(book(self.app, self.cy, self.laser, "2031-03-03T11:00", "2031-03-03T13:00")[0], 201)

    def test_staff_can_cancel_for_a_member(self):
        _, booking = book(self.app, self.bo, self.laser, "2031-03-03T10:00", "2031-03-03T12:00")
        self.assertEqual(self.app.handle("DELETE", f"/bookings/{booking['id']}", self.admin)[0], 200)
        other_admin = signup(self.app, "Harbour Workshop", "Edo Marsh", "edo@harbour.example")
        self.assertEqual(self.app.handle("DELETE", f"/bookings/{booking['id']}", other_admin)[0], 404)

    def test_induction_is_needed_where_the_machine_says_so(self):
        router = add_machine(self.app, self.admin, "CNC router", "cnc", 30, requires_induction=True)
        status, data = book(self.app, self.bo, router, "2031-03-04T10:00", "2031-03-04T11:00")
        self.assertEqual((status, data["error"]), (403, "induction required for this machine"))
        self.app.handle("POST", f"/machines/{router}/inductions", self.admin, {"member_id": self.bo_id})
        self.assertEqual(book(self.app, self.bo, router, "2031-03-04T10:00", "2031-03-04T11:00")[0], 201)
        self.assertEqual(book(self.app, self.admin, router, "2031-03-04T13:00", "2031-03-04T14:00")[0], 201)

    def test_list_is_scoped_and_filtered(self):
        router = add_machine(self.app, self.admin, "CNC router", "cnc", 30)
        book(self.app, self.bo, self.laser, "2031-03-03T10:00", "2031-03-03T12:00")
        book(self.app, self.cy, router, "2031-03-05T10:00", "2031-03-05T12:00")
        book(self.app, self.cy, self.laser, "2031-03-07T10:00", "2031-03-07T12:00")
        other_admin = signup(self.app, "Harbour Workshop", "Edo Marsh", "edo@harbour.example")
        lathe = add_machine(self.app, other_admin, "Lathe")
        book(self.app, other_admin, lathe, "2031-03-03T10:00", "2031-03-03T12:00")

        def starts(token, **query):
            return [b["starts_at"][:10] for b in self.app.handle("GET", "/bookings", token, query=query)[1]["bookings"]]

        self.assertEqual(starts(self.bo), ["2031-03-03", "2031-03-05", "2031-03-07"])
        self.assertEqual(starts(self.bo, machine_id=str(self.laser)), ["2031-03-03", "2031-03-07"])
        self.assertEqual(starts(self.bo, **{"from": "2031-03-04T00:00"}), ["2031-03-05", "2031-03-07"])
        self.assertEqual(starts(self.cy, mine="1"), ["2031-03-05", "2031-03-07"])
        self.assertEqual(starts(other_admin), ["2031-03-03"])
