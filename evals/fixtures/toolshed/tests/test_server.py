import unittest

from helpers import ShedCase
from toolshed import catalog, notify
from toolshed.server import dispatch


class ServerTests(ShedCase):
    def test_checkout_then_return_over_the_api(self):
        status, loan = dispatch(
            self.conn, "POST", "/api/loans",
            {"tool_id": self.saw, "member_id": self.ada}, today=self.today,
        )
        self.assertEqual(status, 201)
        status, body = dispatch(
            self.conn, "POST", "/api/loans/%d/return" % loan["id"], today=self.today
        )
        self.assertEqual((status, body["late_fee_cents"]), (200, 0))

    def test_refusals_are_409(self):
        dispatch(self.conn, "POST", "/api/loans",
                 {"tool_id": self.saw, "member_id": self.ada}, today=self.today)
        status, body = dispatch(self.conn, "POST", "/api/loans",
                                {"tool_id": self.saw, "member_id": self.bo}, today=self.today)
        self.assertEqual(status, 409)
        self.assertIn("already out", body["error"])

    def test_damage_report_needs_a_note(self):
        _, loan = dispatch(self.conn, "POST", "/api/loans",
                           {"tool_id": self.saw, "member_id": self.ada}, today=self.today)
        path = "/api/loans/%d/damage" % loan["id"]
        self.assertEqual(dispatch(self.conn, "POST", path, {"note": " "})[0], 400)
        self.assertEqual(dispatch(self.conn, "POST", path, {"note": "bent blade"})[0], 201)

    def test_clearing_the_waitlist(self):
        catalog.place_hold(self.conn, self.drill, self.bo, self.today)
        status, body = dispatch(self.conn, "DELETE", "/api/tools/%d/holds" % self.drill)
        self.assertEqual((status, body), (204, None))
        self.assertEqual(catalog.hold_count(self.conn, self.drill), 0)

    def test_overdue_reminders_skip_members_without_a_phone(self):
        dispatch(self.conn, "POST", "/api/loans",
                 {"tool_id": self.drill, "member_id": self.ada}, today=self.today)
        dispatch(self.conn, "POST", "/api/loans",
                 {"tool_id": self.saw, "member_id": self.bo}, today=self.today)
        del notify.OUTBOX[:]
        sent = notify.remind_overdue(self.conn, self.today.replace(month=6))
        self.assertEqual(sent, 1)
        self.assertIn("Cordless drill", notify.OUTBOX[0]["body"])


if __name__ == "__main__":
    unittest.main()
