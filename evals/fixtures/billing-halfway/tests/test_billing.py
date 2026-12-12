import unittest

from billing import handlers, reports, repo, services
from billing.money import format_cents


class BillingTest(unittest.TestCase):
    def setUp(self):
        self.conn = repo.connect()
        self.addCleanup(self.conn.close)

    def test_format(self):
        self.assertEqual(format_cents(1234050), "$12,340.50")
        self.assertEqual(format_cents(-5, "EUR"), "-€0.05")

    def test_get_invoice(self):
        status, body = handlers.get_invoice_handler(self.conn, {"id": "7"})
        self.assertEqual((status, body["amount"]), (200, "€70.50"))

    def test_missing_invoice(self):
        self.assertEqual(handlers.get_invoice_handler(self.conn, {"id": "999"})[0], 404)

    def test_page_size_is_capped(self):
        self.assertEqual(len(services.invoice_page(self.conn, 1, 500)), 100)

    def test_late_fee_per_started_week(self):
        self.assertEqual(services.late_fee_cents(10000, 0), 0)
        self.assertEqual(services.late_fee_cents(10000, 1), 100)
        self.assertEqual(services.late_fee_cents(10000, 15), 300)

    def test_late_fee_is_capped(self):
        self.assertEqual(services.late_fee_cents(10000, 400), 1000)

    def test_missing_invoice_message(self):
        self.assertEqual(handlers.get_invoice_handler(self.conn, {"id": "999"})[1], {"error": "Invoice not found"})

    def test_list_has_total(self):
        status, body = handlers.list_invoices_handler(self.conn, {"page": "2", "page_size": "10"})
        self.assertEqual((status, len(body["items"]), body["total"]), (200, 10, 120))

    def test_list_bad_page_is_400(self):
        for params in ({"page": "abc"}, {"page_size": "abc"}, {"page": "1", "page_size": "x"}):
            status, body = handlers.list_invoices_handler(self.conn, params)
            self.assertEqual(status, 400, params)
            self.assertIn("error", body)

    def test_mark_paid(self):
        self.assertEqual(repo.get_invoice(self.conn, 1)["paid"], 0)
        status, body = handlers.mark_paid_handler(self.conn, {"id": "1"})
        self.assertEqual((status, body["paid"]), (200, 1))
        self.assertEqual(repo.get_invoice(self.conn, 1)["paid"], 1)

    def test_mark_paid_missing_is_404(self):
        self.assertEqual(handlers.mark_paid_handler(self.conn, {"id": "999"})[0], 404)
        with self.assertRaises(services.NotFound):
            services.mark_paid(self.conn, 999)

    def test_mark_paid_twice_is_409_and_unchanged(self):
        before = repo.get_invoice(self.conn, 3)
        self.assertEqual(before["paid"], 1)
        status, body = handlers.mark_paid_handler(self.conn, {"id": "3"})
        self.assertEqual(status, 409)
        self.assertIn("error", body)
        self.assertEqual(repo.get_invoice(self.conn, 3), before)


class OverdueReportTest(unittest.TestCase):
    def setUp(self):
        self.conn = repo.connect()
        self.addCleanup(self.conn.close)
        self.today = "2026-06-15"

    def test_only_unpaid_and_due_before_today_oldest_first(self):
        items = reports.overdue(self.conn, self.today)
        self.assertTrue(items)
        self.assertTrue(all(i["paid"] == 0 for i in items))
        self.assertTrue(all(i["due_date"] < self.today for i in items))
        self.assertEqual([i["due_date"] for i in items], sorted(i["due_date"] for i in items))
        expected = {r["id"] for r in (repo.get_invoice(self.conn, n) for n in range(1, 121))
                    if r["paid"] == 0 and r["due_date"] < self.today}
        self.assertEqual({i["id"] for i in items}, expected)

    def test_paid_invoices_never_show_up(self):
        first = reports.overdue(self.conn, self.today)[0]
        services.mark_paid(self.conn, first["id"])
        self.assertNotIn(first["id"], [i["id"] for i in reports.overdue(self.conn, self.today)])

    def test_days_late_and_fee(self):
        # invoice 1: due 2026-02-02, 1050 cents
        item = next(i for i in reports.overdue(self.conn, self.today) if i["id"] == 1)
        self.assertEqual(item["days_late"], 133)
        self.assertEqual(item["late_fee_cents"], services.late_fee_cents(1050, 133))
        self.assertEqual(item["late_fee_cents"], 105)

    def test_due_today_is_not_overdue(self):
        self.assertEqual(reports.overdue(self.conn, "2026-01-01"), [])
