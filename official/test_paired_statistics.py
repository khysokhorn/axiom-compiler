#!/usr/bin/env python3
"""Deterministic validation only; synthetic values are NOT benchmark data."""
import math
import unittest
from run_polybench import paired_median_ratio_ci

class PairedStatisticsTests(unittest.TestCase):
    def test_parity(self):
        result = paired_median_ratio_ci([1.0]*9, [1.0]*9)
        self.assertEqual(result['median_ratio'], 1.0)
        self.assertEqual(result['bootstrap_95pct_ratio'], [1.0, 1.0])

    def test_ratio(self):
        result = paired_median_ratio_ci([2.0]*9, [1.0]*9)
        self.assertEqual(result['bootstrap_95pct_ratio'], [2.0, 2.0])

    def test_deterministic(self):
        a = [1., 2., 3., 4., 5., 6., 7., 8., 9.]
        self.assertEqual(paired_median_ratio_ci(a, [2.]*9),
                         paired_median_ratio_ci(a, [2.]*9))

    def test_invalid(self):
        for a, b in [([1.]*4,[1.]*4), ([1.]*5,[1.]*6),
                     ([0.]*5,[1.]*5), ([math.nan]*5,[1.]*5)]:
            with self.assertRaises(ValueError):
                paired_median_ratio_ci(a, b)

if __name__ == '__main__':
    unittest.main()
