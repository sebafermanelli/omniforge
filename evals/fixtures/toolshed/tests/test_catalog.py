import unittest

from helpers import ShedCase
from toolshed import catalog, loans


class CatalogTests(ShedCase):
    def test_list_is_ordered_by_name(self):
        names = [tool["name"] for tool in catalog.list_tools(self.conn)]
        self.assertEqual(names, ["Cordless drill", "Step ladder", "Tenon saw"])

    def test_search_ignores_case(self):
        found = catalog.search_tools(self.conn, "SAW")
        self.assertEqual([tool["id"] for tool in found], [self.saw])

    def test_tool_on_loan_is_not_available(self):
        loan = loans.checkout_tool(self.conn, self.drill, self.ada, self.today)
        state = catalog.availability(self.conn, self.drill)
        self.assertFalse(state["available"])
        self.assertEqual(state["due_back"], loan["due_on"])

    def test_waitlist(self):
        catalog.place_hold(self.conn, self.drill, self.ada, self.today)
        self.assertEqual(catalog.place_hold(self.conn, self.drill, self.bo, self.today), 2)
        self.assertEqual(catalog.clear_holds(self.conn, self.drill), 2)
        self.assertEqual(catalog.hold_count(self.conn, self.drill), 0)


if __name__ == "__main__":
    unittest.main()
