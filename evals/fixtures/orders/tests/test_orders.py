import unittest

from orders import calc


class CalcTest(unittest.TestCase):
    def test_simple_order(self):
        self.assertEqual(calc([(100, 2)]), [200, 42.0, 15, 257.0])


if __name__ == "__main__":
    unittest.main()
