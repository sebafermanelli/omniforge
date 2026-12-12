import pathlib
import unittest
from html.parser import HTMLParser


class SiteTest(unittest.TestCase):
    def test_index_parses(self):
        html = (pathlib.Path(__file__).resolve().parent.parent / "index.html").read_text(encoding="utf-8")
        HTMLParser().feed(html)
        self.assertIn("<title>Acme</title>", html)


if __name__ == "__main__":
    unittest.main()
