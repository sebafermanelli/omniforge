from riverwatch import config, db, health, ingest, stations

from support import DbCase, samples


class HealthTests(DbCase):

    def test_configured_database_is_not_a_stray(self):
        self.assertNotIn(config.database(), health.stray_databases())

    def test_held_station_lock_is_listed(self):
        with db.Session() as writer:
            writer.query("BEGIN")
            stations.lock(writer, 2)
            held = health.held_locks()
            writer.query("ROLLBACK")
        self.assertEqual([(lock["station_id"], lock["granted"]) for lock in held], [(2, True)])

    def test_no_stray_databases(self):
        self.assertEqual(health.stray_databases(), [])

    def test_open_session_is_listed(self):
        with db.Session() as other:
            other.query("SELECT 1")
            sessions = health.open_sessions()
        self.assertEqual([session["database"] for session in sessions], [config.database()])

    def test_report_is_ok_on_a_server_at_rest(self):
        ingest.record_batch("ALD-1", samples("06:00", 150))
        self.assertEqual(health.report(), {"sessions": 0, "locks": 0, "strays": [], "ok": True})
