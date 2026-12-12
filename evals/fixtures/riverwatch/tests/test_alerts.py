from riverwatch import alerts, db, ingest

from support import DbCase, samples


class AlertTests(DbCase):

    def test_thresholds_must_be_ordered(self):
        with self.assertRaises(ValueError):
            alerts.set_thresholds("ALD-1", 300, 300)
        self.assertEqual(db.one("SELECT watch_cm, flood_cm FROM thresholds WHERE station_id = 1"), ["250", "320"])

    def test_level_below_watch_is_normal(self):
        ingest.record_batch("ALD-1", samples("06:00", 180, 249))
        self.assertEqual(alerts.evaluate("ALD-1"), "normal")
        self.assertEqual(alerts.open_alerts(), [])

    def test_watch_alert_is_raised_at_the_watch_level(self):
        ingest.record_batch("ALD-1", samples("06:00", 240, 250))
        self.assertEqual(alerts.open_alerts(), [("ALD-1", "watch", 250)])

    def test_flood_alert_is_raised_directly(self):
        ingest.record_batch("ALD-1", samples("06:00", 330))
        self.assertEqual(alerts.open_alerts(), [("ALD-1", "flood", 330)])

    def test_watch_escalates_to_flood_and_stays(self):
        ingest.record_batch("ALD-1", samples("06:00", 260))
        ingest.record_batch("ALD-1", samples("06:15", 325))
        ingest.record_batch("ALD-1", samples("06:30", 300))
        self.assertEqual(alerts.history("ALD-1"), [("flood", 325, True)])

    def test_alert_clears_below_watch_and_a_new_one_opens_later(self):
        ingest.record_batch("ALD-1", samples("06:00", 270, 281))
        ingest.record_batch("ALD-1", samples("06:30", 240))
        self.assertEqual(alerts.open_alerts(), [])
        ingest.record_batch("ALD-1", samples("06:45", 255))
        self.assertEqual(alerts.history("ALD-1"), [("watch", 281, False), ("watch", 255, True)])

    def test_open_alerts_list_the_worst_first(self):
        ingest.record_batch("ALD-1", samples("06:00", 255))
        ingest.record_batch("ALD-2", samples("06:00", 400))
        self.assertEqual(alerts.open_alerts(), [("ALD-2", "flood", 388), ("ALD-1", "watch", 255)])
