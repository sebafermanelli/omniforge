from riverwatch import calibration, db, health, ingest, stations

from support import DAY, DbCase, count, samples


class CalibrationTests(DbCase):

    def setUp(self):
        super().setUp()
        ingest.record_batch("ALD-2", samples("06:00", 200, 210))

    def test_offset_makes_the_newest_raw_value_read_the_reference(self):
        offset = calibration.apply("ALD-2", 205)
        self.assertEqual(offset, -5)
        self.assertEqual(stations.get("ALD-2")["offset_cm"], -5)

    def test_newest_reading_is_corrected_and_older_ones_kept(self):
        calibration.apply("ALD-2", 205)
        self.assertEqual(ingest.levels("ALD-2", DAY, "2024-03-02"), [188, 205])

    def test_later_batches_use_the_new_offset(self):
        calibration.apply("ALD-2", 205)
        ingest.record_batch("ALD-2", samples("06:30", 220))
        self.assertEqual(ingest.latest("ALD-2"), ("2024-03-01T06:30", 215))

    def test_history_keeps_old_and_new_offset(self):
        calibration.apply("ALD-2", 205)
        calibration.apply("ALD-2", 214)
        self.assertEqual(calibration.history("ALD-2"), [(205, -12, -5), (214, -5, 4)])

    def test_station_without_readings_is_refused(self):
        with self.assertRaises(ValueError):
            calibration.apply("MIR-1", 100)
        self.assertEqual(count("calibrations"), 0)

    def test_busy_station_is_refused_when_not_waiting(self):
        with db.Session() as other:
            other.query("BEGIN")
            stations.lock(other, 2)
            with self.assertRaises(stations.StationBusy):
                calibration.apply("ALD-2", 205, wait=False)
            other.query("ROLLBACK")
        self.assertEqual(stations.get("ALD-2")["offset_cm"], -12)

    def test_calibration_releases_the_station_lock(self):
        calibration.apply("ALD-2", 205)
        ingest.record_batch("ALD-2", samples("06:30", 220), wait=False)
        self.assertEqual(health.held_locks(), [])
