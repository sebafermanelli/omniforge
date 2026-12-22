import unittest

import build


class BuildTest(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        build.build()

    def test_public_guide_has_its_text(self):
        text = next(build.DIST.rglob("wetsuits/index.html")).read_text(encoding="utf-8")
        self.assertIn("4/3 mm wetsuit", text)

    def test_draft_is_only_a_preview(self):
        self.assertTrue((build.DIST / "preview/surf-trips/index.html").exists())
        self.assertFalse((build.DIST / "guides/surf-trips/index.html").exists())


if __name__ == "__main__":
    unittest.main()
