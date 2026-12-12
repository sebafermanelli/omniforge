from riverwatch import db, health, ingest, stations

from support import DAY, DbCase, count, samples


class IngestTests(DbCase):

    def test_batch_is_stored_with_the_station_offset(self):
        stored = ingest.record_batch("ALD-2", samples("06:00", 200, 204, 209))
        self.assertEqual(stored, 3)
        self.assertEqual(ingest.levels("ALD-2", DAY, "2024-03-02"), [188, 192, 197])

    def test_resent_samples_are_ignored(self):
        ingest.record_batch("ALD-1", samples("06:00", 150, 151))
        stored = ingest.record_batch("ALD-1", samples("06:00", 150, 151, 153, 156))
        self.assertEqual(stored, 2)
        self.assertEqual(count("readings"), 4)

    def test_retired_station_refuses_batches(self):
        stations.retire("MIR-1")
        with self.assertRaises(ValueError):
            ingest.record_batch("MIR-1", samples("06:00", 90))
        self.assertEqual(count("readings"), 0)

    def test_batch_for_unknown_station_raises(self):
        with self.assertRaises(stations.UnknownStation):
            ingest.record_batch("ZZZ-9", samples("06:00", 90))

    def test_latest_is_the_newest_reading(self):
        ingest.record_batch("MIR-1", samples("09:00", 80, 84))
        ingest.record_batch("MIR-1", samples("07:00", 70, 71))
        self.assertEqual(ingest.latest("MIR-1"), ("2024-03-01T09:15", 114))
        self.assertIsNone(ingest.latest("ALD-1"))

    def test_levels_are_limited_to_the_window(self):
        ingest.record_batch("ALD-1", samples("23:30", 140, 141, 142, 143))
        self.assertEqual(ingest.levels("ALD-1", DAY, "2024-03-02"), [140, 141])
        self.assertEqual(ingest.levels("ALD-1", "2024-03-02", "2024-03-03"), [142, 143])

    def test_busy_station_raises_when_not_waiting(self):
        with db.Session() as other:
            other.query("BEGIN")
            stations.lock(other, 1)
            with self.assertRaises(stations.StationBusy):
                ingest.record_batch("ALD-1", samples("06:00", 150), wait=False)
            other.query("ROLLBACK")
        self.assertEqual(count("readings"), 0)

    def test_other_stations_are_not_blocked(self):
        with db.Session() as other:
            other.query("BEGIN")
            stations.lock(other, 1)
            stored = ingest.record_batch("ALD-2", samples("06:00", 200, 201), wait=False)
            other.query("ROLLBACK")
        self.assertEqual(stored, 2)

    def test_batch_leaves_no_session_open(self):
        ingest.record_batch("ALD-1", samples("06:00", 150, 152))
        ingest.record_batch("ALD-2", samples("06:00", 200, 202))
        self.assertEqual(health.open_sessions(), [])
