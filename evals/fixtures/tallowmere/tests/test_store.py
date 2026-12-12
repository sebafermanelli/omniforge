import os
import unittest
from datetime import date

import sample
from store import NotFound, Store, ValidationError

TODAY = date.fromisoformat(sample.TODAY)


class StoreTest(unittest.TestCase):
    def setUp(self):
        self.path = sample.write_store()
        self.addCleanup(os.remove, self.path)
        self.store = Store(self.path)

    def test_singers_are_sorted_by_part_then_name(self):
        names = [s["name"] for s in self.store.singers()]
        self.assertEqual(names, ["Soledad Arrenquist", "Imre Valdekott", "Bao Tranvik"])

    def test_add_singer_validates_and_persists(self):
        with self.assertRaises(ValidationError):
            self.store.add_singer({"name": "", "email": "x@tallowmere.example"})
        with self.assertRaises(ValidationError):
            self.store.add_singer({"name": "Leif Carmichal", "email": "leif@tallowmere.example", "voice_part": "Tenor"})
        singer = self.store.add_singer({"name": " Leif Carmichal ", "email": "leif@tallowmere.example",
                                        "voice_part": "tenor", "phone": "0412 555 019"})
        self.assertEqual((singer["id"], singer["name"], singer["voice_part"]), (4, "Leif Carmichal", "tenor"))
        self.assertEqual(len(Store(self.path).singers()), 4)

    def test_only_upcoming_rehearsals_are_listed(self):
        rows = self.store.rehearsals(today=TODAY)
        self.assertEqual([(r["id"], r["confirmed"], r["piece_count"]) for r in rows], [(2, 1, 2)])
        self.assertEqual(len(self.store.rehearsals(include_past=True)), 2)

    def test_update_notes(self):
        detail = self.store.update_rehearsal(2, {"notes": "Stand in mixed formation."})
        self.assertEqual(detail["notes"], "Stand in mixed formation.")
        with self.assertRaises(ValidationError):
            self.store.update_rehearsal(2, {"notes": "x" * 2001})
        with self.assertRaises(NotFound):
            self.store.update_rehearsal(99, {"notes": ""})

    def test_rsvp_changes_the_summary(self):
        self.store.set_rsvp(2, 3, "yes")
        summary = self.store.summary(today=TODAY)
        self.assertEqual(summary["next_rehearsal"]["id"], 2)
        self.assertEqual((summary["singers_confirmed"], summary["singers_total"], summary["pieces_in_progress"]), (2, 3, 1))

