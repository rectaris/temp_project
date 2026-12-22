import unittest

from stats import average


class AverageTest(unittest.TestCase):
    def test_empty_returns_zero(self):
        self.assertEqual(average([]), 0)

    def test_whole_mean(self):
        self.assertEqual(average([2, 4]), 3)

    def test_fractional_mean(self):
        self.assertEqual(average([1, 2]), 1.5)

    def test_single_value(self):
        self.assertEqual(average([7]), 7)


if __name__ == "__main__":
    unittest.main()
