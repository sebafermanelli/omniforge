import pathlib
import unittest


class LandingTest(unittest.TestCase):
    def test_index_exists(self):
        html = (pathlib.Path(__file__).resolve().parent.parent / "index.html").read_text(encoding="utf-8")
        self.assertIn("<title>Brisa</title>", html)


if __name__ == "__main__":
    unittest.main()
