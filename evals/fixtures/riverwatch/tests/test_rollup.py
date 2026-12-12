from riverwatch import ingest, rollup, stations

from support import DAY, DbCase, samples


class RollupTests(DbCase):

    def test_day_summary_has_min_max_and_mean(self):
        ingest.record_batch("ALD-1", samples("06:00", 150, 160, 171))
        self.assertEqual(rollup.rebuild_day("ALD-1", DAY), 3)
        self.assertEqual(rollup.day("ALD-1", DAY),
                         {"min_cm": 150, "max_cm": 171, "mean_cm": 160.3, "samples": 3})

    def test_rebuild_is_repeatable(self):
        ingest.record_batch("ALD-1", samples("06:00", 150, 160))
        rollup.rebuild_day("ALD-1", DAY)
        ingest.record_batch("ALD-1", samples("06:30", 190))
        self.assertEqual(rollup.rebuild_day("ALD-1", DAY), 3)
        self.assertEqual(rollup.day("ALD-1", DAY)["max_cm"], 190)

    def test_only_that_day_is_counted(self):
        ingest.record_batch("ALD-1", samples("23:30", 140, 141, 180, 181))
        self.assertEqual(rollup.rebuild_day("ALD-1", DAY), 2)
        self.assertEqual(rollup.day("ALD-1", DAY)["max_cm"], 141)

    def test_day_without_readings_has_no_summary(self):
        ingest.record_batch("ALD-1", samples("06:00", 150))
        rollup.rebuild_day("ALD-1", DAY)
        self.assertEqual(rollup.rebuild_day("ALD-1", "2024-03-05"), 0)
        self.assertIsNone(rollup.day("ALD-1", "2024-03-05"))

    def test_rebuild_all_covers_the_stations_in_service(self):
        ingest.record_batch("ALD-1", samples("06:00", 150, 151))
        ingest.record_batch("MIR-1", samples("06:00", 80))
        stations.retire("ALD-2")
        self.assertEqual(rollup.rebuild_all(DAY), {"ALD-1": 2, "MIR-1": 1})

    def test_full_day_of_quarter_hour_samples(self):
        raw = [100 + (index * 7) % 40 for index in range(96)]
        self.assertEqual(ingest.record_batch("MIR-1", samples("00:00", *raw)), 96)
        self.assertEqual(rollup.rebuild_day("MIR-1", DAY), 96)
        summary = rollup.day("MIR-1", DAY)
        self.assertEqual((summary["min_cm"], summary["max_cm"]), (130, 169))
