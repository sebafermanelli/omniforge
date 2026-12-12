import unittest
from datetime import date, timedelta

from helpers import ShedCase
from toolshed import catalog, loans, members


class LoanTests(ShedCase):
    def test_checkout_sets_due_date_on_an_open_day(self):
        loan = loans.checkout_tool(self.conn, self.drill, self.ada, self.today)
        self.assertEqual(loan["due_on"], "2025-03-11")
        self.assertEqual(loan["renewals"], 0)

    def test_tool_cannot_go_out_twice(self):
        loans.checkout_tool(self.conn, self.drill, self.ada, self.today)
        with self.assertRaises(loans.LoanError):
            loans.checkout_tool(self.conn, self.drill, self.bo, self.today)

    def test_renew_counts_from_today_and_stops_at_the_limit(self):
        loan = loans.checkout_tool(self.conn, self.drill, self.ada, self.today)
        later = self.today + timedelta(days=2)
        renewed = loans.renew_loan(self.conn, loan["id"], later)
        self.assertEqual(renewed["due_on"], "2025-03-13")
        loans.renew_loan(self.conn, loan["id"], later)
        with self.assertRaises(loans.LoanError):
            loans.renew_loan(self.conn, loan["id"], later)

    def test_renew_refused_when_somebody_is_waiting(self):
        loan = loans.checkout_tool(self.conn, self.drill, self.ada, self.today)
        catalog.place_hold(self.conn, self.drill, self.bo, self.today)
        with self.assertRaises(loans.LoanError):
            loans.renew_loan(self.conn, loan["id"], self.today)

    def test_late_return_is_charged(self):
        loan = loans.checkout_tool(self.conn, self.drill, self.ada, self.today)
        result = loans.return_tool(self.conn, loan["id"], date(2025, 3, 15))
        self.assertEqual(result["late_fee_cents"], 300)
        self.assertEqual(members.balance_cents(self.conn, self.ada), 300)
        self.assertEqual(result["loan"]["returned_on"], "2025-03-15")

    def test_overdue_list(self):
        first = loans.checkout_tool(self.conn, self.drill, self.ada, self.today)
        loans.checkout_tool(self.conn, self.saw, self.bo, self.today)
        overdue = loans.overdue_loans(self.conn, date(2025, 3, 12))
        self.assertEqual([loan["id"] for loan in overdue], [first["id"]])
        self.assertEqual(overdue[0]["member_name"], "Ada Okafor")


if __name__ == "__main__":
    unittest.main()
