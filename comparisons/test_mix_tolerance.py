import itertools
import unittest
from fractions import Fraction as F

from .mix_tolerance import gap_bounds


class MixToleranceTests(unittest.TestCase):
    def test_all_four_corners_including_opposing_slopes(self):
        first = (F(4, 5), F(3, 4))
        for second in [(F(2, 3), F(7, 8)), (F(7, 8), F(2, 3)), (F(1, 2), F(1, 2))]:
            for tolerance in [F(0), F(1, 10), F(1, 2)]:
                extremes = [F(1, 2) - tolerance, F(1, 2) + tolerance]
                gaps = [
                    a * first[0]
                    + (1 - a) * first[1]
                    - b * second[0]
                    - (1 - b) * second[1]
                    for a, b in itertools.product(extremes, repeat=2)
                ]
                self.assertEqual(
                    gap_bounds(first, second, tolerance), (min(gaps), max(gaps))
                )
        with self.assertRaises(ValueError):
            gap_bounds(first, first, F(3, 4))
