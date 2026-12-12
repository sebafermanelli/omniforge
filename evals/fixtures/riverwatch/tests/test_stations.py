from riverwatch import stations

from support import DbCase, count


class StationTests(DbCase):

    def test_register_returns_the_new_id(self):
        new_id = stations.register("MIR-2", "Mirna", 9.4)
        self.assertEqual(new_id, 4)
        station = stations.get("MIR-2")
        self.assertEqual((station["river"], station["km"], station["offset_cm"]), ("Mirna", 9.4, 0))

    def test_register_rejects_a_code_in_use(self):
        with self.assertRaises(ValueError):
            stations.register("ALD-2", "Aldra", 30.0)
        self.assertEqual(count("stations"), 3)

    def test_register_rejects_a_malformed_code(self):
        for code in ("ald-3", "ALDR-3", "ALD-0", "ALD3"):
            with self.assertRaises(ValueError):
                stations.register(code, "Aldra", 30.0)
        self.assertEqual(count("stations"), 3)

    def test_unknown_station_raises(self):
        with self.assertRaises(stations.UnknownStation):
            stations.get("ZZZ-9")

    def test_active_lists_by_river_then_km(self):
        stations.register("ALD-3", "Aldra", 1.5)
        self.assertEqual([s["code"] for s in stations.active()], ["ALD-3", "ALD-1", "ALD-2", "MIR-1"])

    def test_retired_station_leaves_the_active_list(self):
        stations.retire("ALD-1")
        self.assertEqual([s["code"] for s in stations.active()], ["ALD-2", "MIR-1"])
        self.assertTrue(stations.get("ALD-1")["retired"])
