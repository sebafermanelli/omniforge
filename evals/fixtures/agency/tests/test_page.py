import pathlib
import unittest

HTML = (pathlib.Path(__file__).resolve().parent.parent / "index.html").read_text(encoding="utf-8")


class PageTest(unittest.TestCase):
    def test_four_steps(self):
        for step in ("Listen", "Sketch", "Build", "Hand over"):
            self.assertIn(step, HTML)

    def test_six_clients(self):
        for client in ("Andina", "Borealis", "Cobre", "Delta Sur", "Estuario", "Faro"):
            self.assertIn(client, HTML)


if __name__ == "__main__":
    unittest.main()
